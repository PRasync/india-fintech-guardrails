provider "aws" {
  region = "us-east-1"
}
resource "aws_cloudwatch_log_group" "api_logs" {
  name              = "/quickloan/api"
  retention_in_days = 30
}
