output "swarm_manager_public_ip" {
  value = aws_instance.swarm_manager.public_ip
}

output "k8s_master_public_ip" {
  value = aws_instance.k8s_master.public_ip
}

output "generated_inventory_file" {
  value = local_file.ansible_inventory.filename
}
