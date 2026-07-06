#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

# Configuration variables
PROJECT_ID=$(gcloud config get-value project)
SERVICE_NAME="fisioflow-portal"
REGION="us-central1"

echo "=================================================="
echo "      FisioFlow Agents Cloud Run Deployment       "
echo "=================================================="
echo "Project ID:   $PROJECT_ID"
echo "Service Name: $SERVICE_NAME"
echo "Region:       $REGION"
echo "=================================================="

# Check if project ID is set
if [ -z "$PROJECT_ID" ]; then
    echo "ERROR: Google Cloud project ID is not set. Please run 'gcloud config set project [PROJECT_ID]' first."
    exit 1
fi

echo "Step 1: Submitting build to Google Cloud Build..."
gcloud builds submit --tag gcr.io/$PROJECT_ID/$SERVICE_NAME

echo "Step 2: Deploying to Google Cloud Run..."
gcloud run deploy $SERVICE_NAME \
    --image gcr.io/$PROJECT_ID/$SERVICE_NAME \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --set-env-vars=GOOGLE_API_KEY=""

echo "=================================================="
echo "Deployment Complete!"
echo "Your service should now be live."
echo "Note: If you have a Gemini API key, configure it in the Cloud Run portal"
echo "using the environment variable: GOOGLE_API_KEY"
echo "=================================================="
