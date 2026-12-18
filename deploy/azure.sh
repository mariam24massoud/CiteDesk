#!/usr/bin/env bash
# Run in Azure Cloud Shell (Bash) from the source directory.
set -euo pipefail
cd "$(dirname "$0")/.."
region=${LOCATION:-eastus}
sub=$(az account show --query id -o tsv)
suffix=$(printf "%s" "$sub" | sha256sum | cut -c1-10)
rg="citedesk-demo-$suffix"
registry="citedesk$suffix"
az account show --query '{subscription:name,id:id}' -o table
echo "Deployment creates billable resources in $region, group $rg."
echo "App uses 2 CPUs and 4 GiB RAM. Registry and builds can cost money even when idle."
echo "A demo password will be printed in this terminal. Do not share the terminal output."
if [[ $(az group exists -n "$rg") == true ]]; then
  echo "Group already exists. Stopping to protect existing resources."; exit 1
fi
read -r -p "Type DEPLOY to create this demo: " answer
[[ "$answer" == DEPLOY ]] || exit 1
az extension add -n containerapp --upgrade --only-show-errors
for provider in Microsoft.App Microsoft.OperationalInsights Microsoft.ContainerRegistry Microsoft.ManagedIdentity; do
  az provider register -n "$provider" --wait
done
az group create -n "$rg" -l "$region" -o none
echo "To remove only this demo after review, run az group delete --name $rg"
az acr create -g "$rg" -n "$registry" --sku Basic --role-assignment-mode rbac -o none
server=$(az acr show -n "$registry" --query loginServer -o tsv)
scope=$(az acr show -n "$registry" --query id -o tsv)
identity=$(az identity create -g "$rg" -n puller --query id -o tsv)
principal=$(az identity show --ids "$identity" --query principalId -o tsv)
az role assignment create --assignee-object-id "$principal" --assignee-principal-type ServicePrincipal --role AcrPull --scope "$scope" -o none
az containerapp env create -g "$rg" -n citedesk-env -l "$region" --logs-destination none -o none
# Limit the uploaded build context to source files.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"/{deploy,app/static}
cp deploy/{cloud.Dockerfile,start.sh} "$tmp/deploy/"
cp requirements.txt .dockerignore "$tmp/"
cp app/*.py "$tmp/app/"
cp app/static/{handbook.txt,index.html,style.css,ui.js} "$tmp/app/static/"
(cd "$tmp"; az acr build -r "$registry" -t citedesk:v1 -f deploy/cloud.Dockerfile .)
password=$(openssl rand -hex 20)
url=$(az containerapp create -g "$rg" -n citedesk --environment citedesk-env \
 --image "$server/citedesk:v1" --user-assigned "$identity" --registry-server "$server" \
 --registry-identity "$identity" --cpu 2 --memory 4Gi --min-replicas 0 --max-replicas 1 \
 --ingress external --target-port 8000 --secrets "login=$password" \
 --env-vars CITEDESK_PASSWORD=secretref:login --query properties.configuration.ingress.fqdn -o tsv)
echo "https://$url"
echo "User demo | Password $password"
curl -fsS --retry 8 --retry-all-errors --retry-delay 5 -u "demo:$password" "https://$url/api/models"
