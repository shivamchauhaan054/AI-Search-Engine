
# Backend Deployment Script
# Project: marketing-ai-477212

$PROJECT_ID = "marketing-ai-477212"
$REGION = "us-central1"
$SERVICE_NAME = "ai-backend"

Write-Host ">>> Deploying BACKEND to $PROJECT_ID ($REGION)..." -ForegroundColor Cyan

# 1. Config
gcloud config set project $PROJECT_ID
gcloud config set run/region $REGION

# 2. Prepare Env Vars (Filter out PORT)
Set-Location backend
$env_vars = @()
Get-Content .env | ForEach-Object {
    if ($_ -match "^[^#].*=") { 
        # Check if line starts with PORT=
        if ($_ -notmatch "^PORT=") {
            $env_vars += $_.Trim()
        }
    }
}
$env_string = $env_vars -join ","
Write-Host "   Env Vars Prepared (PORT excluded)."

# 3. Build
Write-Host "   Building Container..."
gcloud builds submit --tag gcr.io/$PROJECT_ID/$SERVICE_NAME .

# 4. Deploy
Write-Host "   Deploying Service..."
gcloud run deploy $SERVICE_NAME `
    --image gcr.io/$PROJECT_ID/$SERVICE_NAME `
    --platform managed `
    --allow-unauthenticated `
    --set-env-vars "$env_string" `
    --memory 4Gi `
    --timeout 300 `
    --quiet

# 5. Output
$URL = (gcloud run services describe $SERVICE_NAME --format 'value(status.url)').Trim()
Set-Location ..

Write-Host "`n>>> BACKEND DEPLOYED SUCCESSFULY: $URL" -ForegroundColor Green
Write-Host "Copy this URL. You will need it for the frontend deployment."
