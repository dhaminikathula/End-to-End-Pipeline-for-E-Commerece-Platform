#!/bin/bash
echo "Setting up E-commerce Data Pipeline Environment..."

# Install Python dependencies
pip install -r requirements.txt

# Create .env from example if not exists
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env file. Please update with your credentials."
fi

# Create directories if they don't exist
mkdir -p data/raw data/staging data/processed logs

echo "Setup complete!"
