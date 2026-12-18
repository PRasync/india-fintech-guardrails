provider "aws" {
  region = "ap-south-1"
}
resource "aws_cloudwatch_log_group" "api_logs" {
  name              = "/fairloan/api"
  retention_in_days = 400
}
