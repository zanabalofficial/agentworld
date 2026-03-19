# AgentWorld Terraform Configuration
# AWS EKS Infrastructure

terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.11"
    }
  }
  
  backend "s3" {
    bucket = "agentworld-terraform-state"
    key    = "infrastructure/terraform.tfstate"
    region = "us-east-1"
  }
}

# ============== PROVIDERS ==============

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "AgentWorld"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

provider "kubernetes" {
  host                   = module.eks.cluster_endpoint
  cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
  
  exec {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args        = ["eks", "get-token", "--cluster-name", module.eks.cluster_name]
  }
}

provider "helm" {
  kubernetes {
    host                   = module.eks.cluster_endpoint
    cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
    
    exec {
      api_version = "client.authentication.k8s.io/v1beta1"
      command     = "aws"
      args        = ["eks", "get-token", "--cluster-name", module.eks.cluster_name]
    }
  }
}

# ============== VARIABLES ==============

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "production"
}

variable "cluster_name" {
  description = "EKS cluster name"
  type        = string
  default     = "agentworld"
}

variable "cluster_version" {
  description = "Kubernetes version"
  type        = string
  default     = "1.28"
}

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "Availability zones"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b", "us-east-1c"]
}

# ============== VPC ==============

module "vpc" {
  source = "terraform-aws-modules/vpc/aws"
  
  name = "agentworld-vpc"
  cidr = var.vpc_cidr
  
  azs               = var.availability_zones
  private_subnets   = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets    = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  database_subnets = ["10.0.201.0/24", "10.0.202.0/24", "10.0.203.0/24"]
  
  enable_nat_gateway     = true
  single_nat_gateway     = false
  enable_dns_hostnames   = true
  enable_dns_support     = true
  
  tags = {
    Name = "agentworld-vpc"
  }
}

# ============== EKS CLUSTER ==============

module "eks" {
  source = "terraform-aws-modules/eks/aws"
  
  cluster_name    = var.cluster_name
  cluster_version = var.cluster_version
  
  vpc_id                         = module.vpc.vpc_id
  subnet_ids                     = module.vpc.private_subnets
  cluster_endpoint_public_access = true
  
  eks_managed_node_group_defaults = {
    ami_type       = "AL2_x86_64"
    instance_types = ["m5.large"]
  }
  
  eks_managed_node_groups = {
    # General nodes
    general = {
      name = "general"
      
      instance_types = ["m5.xlarge"]
      capacity_type  = "ON_DEMAND"
      
      min_size     = 3
      max_size     = 20
      desired_size = 5
      
      labels = {
        tier = "general"
      }
    }
    
    # GPU nodes for rendering
    rendering = {
      name = "rendering"
      
      instance_types = ["g4dn.xlarge"]
      capacity_type  = "ON_DEMAND"
      
      min_size     = 0
      max_size     = 10
      desired_size = 2
      
      labels = {
        tier = "rendering"
      }
      
      taints = [{
        key    = "nvidia.com/gpu"
        value  = "present"
        effect = "NO_SCHEDULE"
      }]
    }
  }
  
  tags = {
    Name = "agentworld-eks"
  }
}

# ============== RDS (PostgreSQL) ==============

module "rds" {
  source = "terraform-aws-modules/rds/aws"
  
  identifier = "agentworld-postgres"
  
  engine               = "postgres"
  engine_version      = "16.1"
  family              = "postgres16"
  instance_class      = "db.r6g.xlarge"
  allocated_storage   = 100
  max_allocated_storage = 1000
  
  db_name  = "agentworld"
  username = "agentworld"
  password = var.db_password
  
  vpc_security_group_ids = [module.vpc.default_security_group]
  subnet_ids             = module.vpc.database_subnets
  
  backup_retention_period = 7
  backup_window           = "03:00-04:00"
  maintenance_window      = "mon:04:00-mon:05:00"
  
  deletion_protection = true
  
  tags = {
    Name = "agentworld-rds"
  }
}

# ============== ELASTICACHE (Redis) ==============

module "redis" {
  source = "terraform-aws-modules/elasticache/aws"
  
  cluster_id           = "agentworld-redis"
  engine              = "redis"
  engine_version      = "7.0"
  node_type           = "cache.r6g.xlarge"
  num_cache_nodes     = 3
  parameter_group_name = "default.redis7"
  
  port                 = 6379
  at_rest_encryption   = true
  transit_encryption   = true
  auth_token_enabled   = true
  auth_token          = var.redis_auth_token
  
  vpc_security_group_ids = [module.vpc.default_security_group]
  subnet_ids            = module.vpc.database_subnets
  
  automatic_failover_enabled = true
  multi_az_enabled          = true
  
  tags = {
    Name = "agentworld-redis"
  }
}

# ============== SECRETS ==============

resource "aws_secrets_manager_secret" "agentworld" {
  name = "agentworld/production"
  
  recovery_window_in_days = 7
  
  tags = {
    Name = "agentworld-secrets"
  }
}

resource "aws_secrets_manager_secret_version" "agentworld" {
  secret_id = aws_secrets_manager_secret.agentworld.id
  
  secret_string = jsonencode({
    "jwt_secret"        = var.jwt_secret,
    "db_password"      = var.db_password,
    "redis_auth_token" = var.redis_auth_token,
    "api_key"           = var.api_key,
  })
}

# ============== S3 BUCKET FOR ARTIFACTS ==============

resource "aws_s3_bucket" "agentworld_artifacts" {
  bucket = "agentworld-artifacts-${var.environment}"
  
  tags = {
    Name = "agentworld-artifacts"
  }
}

resource "aws_s3_bucket_versioning" "agentworld_artifacts" {
  bucket = aws_s3_bucket.agentworld_artifacts.id
  
  versioning_configuration {
    status = "Enabled"
  }
}

# ============== OUTPUTS ==============

output "cluster_endpoint" {
  description = "EKS cluster endpoint"
  value       = module.eks.cluster_endpoint
}

output "cluster_name" {
  description = "EKS cluster name"
  value       = module.eks.cluster_name
}

output "rds_endpoint" {
  description = "RDS PostgreSQL endpoint"
  value       = module.rds.db_instance_endpoint
}

output "redis_endpoint" {
  description = "Redis endpoint"
  value       = module.redis.redis_endpoint
}

# ============== SENSITIVE VARIABLES ==============

variable "db_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}

variable "redis_auth_token" {
  description = "Redis auth token"
  type        = string
  sensitive   = true
}

variable "jwt_secret" {
  description = "JWT secret key"
  type        = string
  sensitive   = true
}

variable "api_key" {
  description = "API key for external services"
  type        = string
  sensitive   = true
}
