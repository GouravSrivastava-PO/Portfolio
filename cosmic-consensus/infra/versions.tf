terraform {
  required_version = ">= 1.6"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 6.0" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
  }
  # Local state only (kept outside git by .gitignore). No S3 backend, so no S3 bucket.
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { app = "cosmic-consensus", managed_by = "terraform" }
  }
}
