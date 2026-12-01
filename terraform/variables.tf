variable "aws_region" {
  description = "AWS region for this demonstration. Select a region that supports CodeBuild and EC2."
  type        = string
  default     = "ap-south-1"
}
variable "vpc_id" {
  description = "Existing VPC ID for the demonstration EC2 instance."
  type        = string
}
variable "subnet_id" {
  description = "Public subnet in the VPC with an internet route; required for a public app URL without a NAT Gateway."
  type        = string
}
variable "instance_type" {
  description = "Small EC2 size for one active demonstration application."
  type        = string
  default     = "t3.micro"
}
