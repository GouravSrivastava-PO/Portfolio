data "aws_caller_identity" "me" {}

resource "random_id" "suffix" {
  byte_length = 3
}

locals {
  prefix      = "/${var.name}"
  auth_domain = "https://${aws_cognito_user_pool_domain.this.domain}.auth.${var.region}.amazoncognito.com"
  app_url     = aws_lambda_function_url.this.function_url
}

# ---------------------------------------------------------------- DynamoDB (always-free: provisioned only)
resource "aws_dynamodb_table" "this" {
  name                        = var.name
  billing_mode                = "PROVISIONED"
  read_capacity               = 5
  write_capacity              = 5
  hash_key                    = "pk"
  range_key                   = "sk"
  deletion_protection_enabled = var.deletion_protection

  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  ttl {
    attribute_name = "ttl"
    enabled        = true
  }
  # Default encryption with an AWS owned key (free). No auto scaling, no PITR, no streams.
}

# ---------------------------------------------------------------- Cognito (Essentials: 10,000 MAU free)
resource "aws_cognito_user_pool" "this" {
  name                     = var.name
  user_pool_tier           = "ESSENTIALS"
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  deletion_protection      = var.deletion_protection ? "ACTIVE" : "INACTIVE"
  mfa_configuration        = "OFF"

  admin_create_user_config {
    allow_admin_create_user_only = true # invite only
  }

  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_uppercase                = true
    require_numbers                  = true
    require_symbols                  = false
    temporary_password_validity_days = 7
    password_history_size            = 0
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }

  email_configuration {
    email_sending_account = "COGNITO_DEFAULT" # free, enough for invites and verification
  }

  sign_in_policy {
    allowed_first_auth_factors = var.enable_passkeys ? ["PASSWORD", "WEB_AUTHN"] : ["PASSWORD"]
  }

  dynamic "web_authn_configuration" {
    for_each = var.enable_passkeys ? [1] : []
    content {
      user_verification = "preferred"
    }
  }
}

resource "aws_cognito_user_pool_domain" "this" {
  domain                = "${var.name}-${random_id.suffix.hex}"
  user_pool_id          = aws_cognito_user_pool.this.id
  managed_login_version = 2
}

resource "aws_cognito_user_pool_client" "web" {
  name                                 = "${var.name}-web"
  user_pool_id                         = aws_cognito_user_pool.this.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid", "email"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = [local.app_url]
  logout_urls                          = [local.app_url]
  explicit_auth_flows                  = ["ALLOW_USER_AUTH", "ALLOW_USER_SRP_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
  access_token_validity                = 60
  id_token_validity                    = 60
  refresh_token_validity               = 30
  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
}

resource "aws_cognito_managed_login_branding" "web" {
  user_pool_id                = aws_cognito_user_pool.this.id
  client_id                   = aws_cognito_user_pool_client.web.id
  use_cognito_provided_values = true
}

# ---------------------------------------------------------------- SSM Parameter Store (standard tier, free)
resource "random_bytes" "data_key" {
  length = 32
}

resource "aws_ssm_parameter" "data_key" {
  name        = "${local.prefix}/data_key"
  description = "AES-256-GCM key for birth data and readings (base64)"
  type        = "SecureString" # encrypted with the AWS managed aws/ssm key: no KMS key charge
  tier        = "Standard"
  value       = random_bytes.data_key.base64
  lifecycle {
    ignore_changes = [value] # rotate with scripts/rotate_data_key.py, never by re-apply
  }
}

resource "aws_ssm_parameter" "user_pool_id" {
  name  = "${local.prefix}/user_pool_id"
  type  = "String"
  value = aws_cognito_user_pool.this.id
}

resource "aws_ssm_parameter" "client_id" {
  name  = "${local.prefix}/client_id"
  type  = "String"
  value = aws_cognito_user_pool_client.web.id
}

resource "aws_ssm_parameter" "auth_domain" {
  name  = "${local.prefix}/auth_domain"
  type  = "String"
  value = local.auth_domain
}

# ---------------------------------------------------------------- Lambda + Function URL
resource "aws_cloudwatch_log_group" "fn" {
  name              = "/aws/lambda/${var.name}"
  retention_in_days = 7
}

resource "aws_iam_role" "fn" {
  name = "${var.name}-fn"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role_policy" "fn" {
  name = "${var.name}-fn"
  role = aws_iam_role.fn.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "Table"
        Effect   = "Allow"
        Action   = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query", "dynamodb:DeleteItem", "dynamodb:BatchWriteItem"]
        Resource = aws_dynamodb_table.this.arn
      },
      {
        Sid      = "Params"
        Effect   = "Allow"
        Action   = ["ssm:GetParameters"]
        Resource = "arn:aws:ssm:${var.region}:${data.aws_caller_identity.me.account_id}:parameter${local.prefix}/*"
      },
      {
        Sid      = "DeleteOwnUser"
        Effect   = "Allow"
        Action   = ["cognito-idp:AdminDeleteUser"]
        Resource = aws_cognito_user_pool.this.arn
      },
      {
        Sid      = "Logs"
        Effect   = "Allow"
        Action   = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "${aws_cloudwatch_log_group.fn.arn}:*"
      }
    ]
  })
}

resource "aws_lambda_function" "this" {
  function_name                  = var.name
  role                           = aws_iam_role.fn.arn
  runtime                        = "python3.12"
  architectures                  = ["x86_64"] # pyswisseph build is x86_64; same always-free allowance as arm64
  handler                        = "cosmic.api.handler.lambda_handler"
  filename                       = var.lambda_zip
  source_code_hash               = filebase64sha256(var.lambda_zip)
  memory_size                    = 512
  timeout                        = 10
  reserved_concurrent_executions = var.reserved_concurrency
  environment {
    variables = {
      COSMIC_TABLE                 = aws_dynamodb_table.this.name
      COSMIC_SSM_PREFIX            = local.prefix
      COSMIC_STATIC_DIR            = "/var/task/frontend"
      COSMIC_READINGS_PER_DAY      = tostring(var.readings_per_day)
      COSMIC_PROFILE_EDITS_PER_DAY = tostring(var.profile_edits_per_day)
    }
  }
  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.fn.name
  }
  depends_on = [aws_iam_role_policy.fn]
}

resource "aws_lambda_function_url" "this" {
  function_name      = aws_lambda_function.this.function_name
  authorization_type = "NONE" # the app checks Cognito tokens itself; static shell is public
}

resource "aws_lambda_permission" "url" {
  statement_id           = "FunctionUrlPublic"
  action                 = "lambda:InvokeFunctionUrl"
  function_name          = aws_lambda_function.this.function_name
  principal              = "*"
  function_url_auth_type = "NONE"
}

resource "aws_lambda_permission" "url_invoke" {
  statement_id             = "FunctionUrlInvoke"
  action                   = "lambda:InvokeFunction"
  function_name            = aws_lambda_function.this.function_name
  principal                = "*"
  invoked_via_function_url = true
}

# ---------------------------------------------------------------- free quota request (10 -> 1000)
resource "aws_servicequotas_service_quota" "lambda_concurrency" {
  count        = var.request_concurrency_quota ? 1 : 0
  service_code = "lambda"
  quota_code   = "L-B99A9384" # Concurrent executions
  value        = 1000
}
