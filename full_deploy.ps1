
# Full Deployment Script for Marketing AI (GCP)
# User: sksingh887378barat@gmail.com
# Project: marketing-ai-477212

$PROJECT_ID = "marketing-ai-477212"
$REGION = "us-central1"
$BACKEND_SERVICE = "ai-backend"
$FRONTEND_SERVICE = "ai-frontend"

Write-Host ">>> Initializing Deployment for Project: $PROJECT_ID" -ForegroundColor Cyan

# 1. Configure GCloud
gcloud config set project $PROJECT_ID
gcloud config set run/region $REGION

# =================================================================================
# 2. DEPLOY BACKEND (With PORT filter & Resource Limits)
# =================================================================================
Write-Host ">>> Deploying Backend..." -ForegroundColor Yellow
Set-Location backend

# Read secrets from .env but filter out PORT
$env_vars = @()
Get-Content .env | ForEach-Object {
    if ($_ -match "^[^#].*=") { 
        if ($_ -notmatch "^PORT=") {
            $env_vars += $_.Trim()
        }
    }
}
$env_string = $env_vars -join ","

# Build Backend Image (Uses CPU-only torch Dockerfile)
Write-Host "   Building Backend Container..."
gcloud builds submit --tag gcr.io/$PROJECT_ID/$BACKEND_SERVICE .

# Deploy Backend Service (4GiB RAM, 300s Timeout)
Write-Host "   Deploying Backend to Cloud Run..."
gcloud run deploy $BACKEND_SERVICE `
    --image gcr.io/$PROJECT_ID/$BACKEND_SERVICE `
    --platform managed `
    --allow-unauthenticated `
    --set-env-vars "$env_string" `
    --memory 4Gi `
    --timeout 300 `
    --quiet

# Get Backend URL
$BACKEND_URL = (gcloud run services describe $BACKEND_SERVICE --format 'value(status.url)').Trim()
Write-Host ">>> Backend Deployed: $BACKEND_URL" -ForegroundColor Green

Set-Location ..

# =================================================================================
# 3. DEPLOY FRONTEND (With Clerk Key & Backend URL)
# =================================================================================
Write-Host ">>> Deploying Frontend..." -ForegroundColor Yellow
Set-Location frontend

# Extract Clerk Key
$ClerkKey = $null
Get-Content .env | ForEach-Object {
    if ($_ -match "^VITE_CLERK_PUBLISHABLE_KEY=(.*)") {
        $ClerkKey = $matches[1].Trim()
    }
}

if (-not $ClerkKey) {
    Write-Warning "Missing VITE_CLERK_PUBLISHABLE_KEY in frontend/.env!"
}

# Generate Cloud Build Config (Injects both API URL and Clerk Key)
$cloudbuild_yaml = @"
steps:
- name: 'gcr.io/cloud-builders/docker'
  args: [ 'build', '-t', 'gcr.io/$PROJECT_ID/$FRONTEND_SERVICE', 
          '--build-arg', 'VITE_API_BASE_URL=$BACKEND_URL', 
          '--build-arg', 'VITE_CLERK_PUBLISHABLE_KEY=$ClerkKey', 
          '.' ]
images:
- 'gcr.io/$PROJECT_ID/$FRONTEND_SERVICE'
"@
$cloudbuild_yaml | Out-File -Encoding ASCII cloudbuild.yaml

Write-Host "   Building Frontend Container..."
gcloud builds submit --config cloudbuild.yaml .
Remove-Item cloudbuild.yaml

# Deploy Frontend Service
Write-Host "   Deploying Frontend to Cloud Run..."
gcloud run deploy $FRONTEND_SERVICE `
    --image gcr.io/$PROJECT_ID/$FRONTEND_SERVICE `
    --platform managed `
    --allow-unauthenticated `
    --quiet

# Get Frontend URL
$FRONTEND_URL = (gcloud run services describe $FRONTEND_SERVICE --format 'value(status.url)').Trim()

Set-Location ..

# =================================================================================
# SUMMARY
# =================================================================================
Write-Host "`n=======================================================" -ForegroundColor Cyan
Write-Host "   DEPLOYMENT COMPLETE"
Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host "Backend API:  $BACKEND_URL" -ForegroundColor Green
Write-Host "Frontend App: $FRONTEND_URL" -ForegroundColor Green
Write-Host "You can now visit the Frontend URL."
Write-Host "=======================================================" -ForegroundColor Cyan
