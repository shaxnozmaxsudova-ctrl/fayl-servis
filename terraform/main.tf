terraform {
  required_providers {
    kubectl = { source = "alekc/kubectl", version = "~> 2.0" }
  }
}

provider "kubectl" {
  config_path    = "~/.kube/config"
  config_context = "kind-knative"
}

variable "api_key" {
  type      = string
  sensitive = true
}

resource "kubectl_manifest" "secret" {
  yaml_body = yamlencode({
    apiVersion = "v1"
    kind       = "Secret"
    metadata   = { name = "fayl-secrets", namespace = "default" }
    stringData = { API_KEY = var.api_key }
  })
  sensitive_fields = ["stringData"]
}

resource "kubectl_manifest" "servis" {
  yaml_body  = file("${path.module}/../service.yaml")
  depends_on = [kubectl_manifest.secret]
}

resource "kubectl_manifest" "ingress" {
  yaml_body = file("${path.module}/kourier.yaml")
}
