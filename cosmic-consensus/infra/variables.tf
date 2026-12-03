variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "name" {
  type    = string
  default = "cosmic-consensus"
}

variable "lambda_zip" {
  description = "Built by scripts/build_lambda.py"
  type        = string
  default     = "../dist/lambda.zip"
}

variable "reserved_concurrency" {
  description = "Hard cap on parallel instances. -1 = unreserved. Set to 2 once the account concurrency quota is above 10; 0 = kill switch."
  type        = number
  default     = -1
}

variable "request_concurrency_quota" {
  description = "File a (free) Service Quotas request to raise Lambda concurrent executions to 1000."
  type        = bool
  default     = true
}

variable "enable_passkeys" {
  description = "Allow passkey sign-in alongside email + password (Cognito Essentials, managed login v2)."
  type        = bool
  default     = true
}

variable "readings_per_day" {
  type    = number
  default = 30
}

variable "profile_edits_per_day" {
  type    = number
  default = 5
}

variable "deletion_protection" {
  description = "Protects the table and user pool from accidental deletion. Set false before terraform destroy."
  type        = bool
  default     = true
}
