output "app_url" {
  value = local.app_url
}

output "user_pool_id" {
  value = aws_cognito_user_pool.this.id
}

output "auth_domain" {
  value = local.auth_domain
}

output "invite_command" {
  description = "Run with a real email address to invite a user"
  value       = "aws cognito-idp admin-create-user --region ${var.region} --user-pool-id ${aws_cognito_user_pool.this.id} --username YOUR_EMAIL --user-attributes Name=email,Value=YOUR_EMAIL Name=email_verified,Value=true --desired-delivery-mediums EMAIL"
}

output "kill_switch_command" {
  value = "aws lambda put-function-concurrency --region ${var.region} --function-name ${aws_lambda_function.this.function_name} --reserved-concurrent-executions 0"
}

output "concurrency_quota_request_status" {
  value = try(aws_servicequotas_service_quota.lambda_concurrency[0].request_status, "not requested")
}
