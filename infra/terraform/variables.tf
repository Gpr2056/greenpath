variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "production"
}

variable "instance_type" {
  description = "EC2 instance type (t3.micro is AWS free-tier eligible)"
  type        = string
  default     = "t3.micro"
}

variable "key_name" {
  description = "Name of existing EC2 key pair for SSH access"
  type        = string
  default     = "greenpath-key"
}

variable "root_volume_size" {
  description = "Root EBS storage size in GB (Free tier covers up to 30 GB)"
  type        = number
  default     = 30
}
