#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Provisions the AWS infrastructure with the AWS CLI (run once from your PC):
#   - SSH key pair            (saved to ~/.ssh/<KEY_NAME>.pem, chmod 400)
#   - least-privilege Security Group:
#       22/tcp  SSH   -> only YOUR current public IP (/32)
#       80/tcp  HTTP  -> 0.0.0.0/0  (web UI + /api proxy)
#       443/tcp HTTPS -> 0.0.0.0/0  (reserved for TLS)
#     The PHP (8000) and ML (5000) ports are NOT opened.
#   - Ubuntu 24.04 LTS EC2 instance bootstrapped by user-data.sh
#
# Prerequisites: aws CLI v2 configured (`aws configure`) with EC2 permissions.
# Usage:  REGION=eu-north-1 INSTANCE_TYPE=t3.small ./deploy/aws/provision-ec2.sh
# ---------------------------------------------------------------------------
set -euo pipefail

REGION="${REGION:-us-east-1}"
INSTANCE_TYPE="${INSTANCE_TYPE:-t3.small}"
KEY_NAME="${KEY_NAME:-fraud-detection-key}"
SG_NAME="${SG_NAME:-fraud-detection-sg}"
NAME_TAG="${NAME_TAG:-fraud-detection-capstone}"
VOLUME_GB="${VOLUME_GB:-20}"
HERE="$(cd "$(dirname "$0")" && pwd)"

aws() { command aws --region "$REGION" "$@"; }

echo "==> Region: $REGION, instance type: $INSTANCE_TYPE"

AMI_ID=$(aws ssm get-parameter \
  --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query Parameter.Value --output text)
echo "==> Ubuntu 24.04 AMI: $AMI_ID"

KEY_FILE="$HOME/.ssh/${KEY_NAME}.pem"
if ! aws ec2 describe-key-pairs --key-names "$KEY_NAME" >/dev/null 2>&1; then
  mkdir -p "$HOME/.ssh"
  aws ec2 create-key-pair --key-name "$KEY_NAME" --key-type ed25519 \
    --query KeyMaterial --output text > "$KEY_FILE"
  chmod 400 "$KEY_FILE"
  echo "==> Created key pair, private key: $KEY_FILE"
else
  echo "==> Key pair $KEY_NAME already exists (private key expected at $KEY_FILE)"
fi

VPC_ID=$(aws ec2 describe-vpcs --filters Name=isDefault,Values=true --query 'Vpcs[0].VpcId' --output text)
SG_ID=$(aws ec2 describe-security-groups --filters Name=group-name,Values="$SG_NAME" Name=vpc-id,Values="$VPC_ID" \
  --query 'SecurityGroups[0].GroupId' --output text 2>/dev/null || echo None)
if [ "$SG_ID" = "None" ] || [ -z "$SG_ID" ]; then
  SG_ID=$(aws ec2 create-security-group --group-name "$SG_NAME" --vpc-id "$VPC_ID" \
    --description "Fraud detection capstone: SSH from admin IP, HTTP/HTTPS public" --query GroupId --output text)
  MY_IP=$(curl -fsS https://checkip.amazonaws.com | tr -d '[:space:]')
  aws ec2 authorize-security-group-ingress --group-id "$SG_ID" --ip-permissions \
    "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=${MY_IP}/32,Description='SSH admin only'}]" \
    "IpProtocol=tcp,FromPort=80,ToPort=80,IpRanges=[{CidrIp=0.0.0.0/0,Description='HTTP web UI and API proxy'}]" \
    "IpProtocol=tcp,FromPort=443,ToPort=443,IpRanges=[{CidrIp=0.0.0.0/0,Description='HTTPS'}]" >/dev/null
  echo "==> Created security group $SG_ID (SSH only from ${MY_IP}/32)"
else
  echo "==> Reusing security group $SG_ID"
fi

INSTANCE_ID=$(aws ec2 run-instances \
  --image-id "$AMI_ID" --instance-type "$INSTANCE_TYPE" --key-name "$KEY_NAME" \
  --security-group-ids "$SG_ID" \
  --block-device-mappings "DeviceName=/dev/sda1,Ebs={VolumeSize=${VOLUME_GB},VolumeType=gp3,DeleteOnTermination=true}" \
  --metadata-options "HttpTokens=required,HttpEndpoint=enabled" \
  --user-data "file://${HERE}/user-data.sh" \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=${NAME_TAG}}]" \
  --query 'Instances[0].InstanceId' --output text)
echo "==> Launched $INSTANCE_ID, waiting for it to run..."
aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"

PUBLIC_IP=$(aws ec2 describe-instances --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)

cat <<EOF

Instance:   $INSTANCE_ID ($INSTANCE_TYPE, Ubuntu 24.04)
Public IP:  $PUBLIC_IP
SSH:        ssh -i $KEY_FILE ubuntu@$PUBLIC_IP
Bootstrap:  ssh ... 'tail -f /var/log/cloud-init-output.log'   (~6-10 min: Docker install + image builds)
Web UI:     http://$PUBLIC_IP/
API health: http://$PUBLIC_IP/api/health

Security group rules:
EOF
aws ec2 describe-security-groups --group-ids "$SG_ID" \
  --query 'SecurityGroups[0].IpPermissions[].{Port:FromPort,Source:IpRanges[0].CidrIp,Note:IpRanges[0].Description}' --output table
