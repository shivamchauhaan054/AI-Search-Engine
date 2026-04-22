
# Frontend Deployment Script
# Project: marketing-ai-477212

param(
    [Parameter(Mandatory = $false)]
    [string]$BackendUrl
)

$PROJECT_ID = "marketing-ai-477212"
$REGION = "us-central1"
$SERVICE_NAME = "ai-frontend"

# Prompt for URL if not provided
if (-not $BackendUrl) {
    $BackendUrl = Read-Host "Enter the deployed Backend URL (e.g. https://ai-backend-...run.app)"
}

if (-not $BackendUrl) {
    Write-Error "Backend URL is required!"
    exit 1
}

Write-Host ">>> Deploying FRONTEND to $PROJECT_ID with API=$BackendUrl..." -ForegroundColor Cyan

# 1. Config
gcloud config set project $PROJECT_ID
gcloud config set run/region $REGION

Set-Location frontend

# 2. Extract Clerk Key from .env
$ClerkKey = $null
Get-Content .env | ForEach-Object {
    if ($_ -match "^VITE_CLERK_PUBLISHABLE_KEY=(.*)") {
        $ClerkKey = $matches[1].Trim()
    }
}

if (-not $ClerkKey) {
    Write-Warning "Could not find VITE_CLERK_PUBLISHABLE_KEY in .env. App may crash."
}

# 3. Generate Cloud Build Config
# We do this to robustly pass the build-arg to Docker
$cloudbuild_yaml = @"
steps:
- name: 'gcr.io/cloud-builders/docker'
  args: [ 'build', '-t', 'gcr.io/$PROJECT_ID/$SERVICE_NAME', '--build-arg', 'VITE_API_BASE_URL=$BackendUrl', '--build-arg', 'VITE_CLERK_PUBLISHABLE_KEY=$ClerkKey', '.' ]
images:
- 'gcr.io/$PROJECT_ID/$SERVICE_NAME'
"@
$cloudbuild_yaml | Out-File -Encoding ASCII cloudbuild.yaml

# 4. Build
Write-Host "   Building Container (Injecting API URL)..."
gcloud builds submit --config cloudbuild.yaml .
Remove-Item cloudbuild.yaml

# 4. Deploy
Write-Host "   Deploying Service..."
gcloud run deploy $SERVICE_NAME `
    --image gcr.io/$PROJECT_ID/$SERVICE_NAME `
    --platform managed `
    --allow-unauthenticated `
    --quiet

# 5. Output
$URL = (gcloud run services describe $SERVICE_NAME --format 'value(status.url)').Trim()
Set-Location ..

Write-Host "`n>>> FRONTEND DEPLOYED SUCCESSFULY: $URL" -ForegroundColor Green
Write-Host "Open this URL in your browser to verify the app works."
