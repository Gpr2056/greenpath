output"public_ip" {
  description = "Public IP address of the GreenPath EC2 instance"
  value       = aws_instance.greenpath_server.public_ip
}

output "public_dns" {
  description = "Public DNS name of the GreenPath EC2 instance"
  value       = aws_instance.greenpath_server.public_dns
}

output "web_url" {
  description = "Direct URL to access the GreenPath React Web Portal"
  value       = "http://${aws_instance.greenpath_server.public_ip}"
}

output "api_url" {
  description = "Direct URL to access the GreenPath FastAPI Swagger Docs"
  value       = "http://${aws_instance.greenpath_server.public_ip}:8000/docs"
}

output "ssh_command" {
  description = "Command to SSH into the instance"
  value       = "ssh -i ${var.key_name}.pem ubuntu@${aws_instance.greenpath_server.public_ip}"
}
