
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

echo "Creating virtual environment..."
python3 -m venv .venv

echo "Upgrading pip into venv..."
.venv/bin/python -m pip install --upgrade pip

echo "Installing Python dependencies into venv..."
.venv/bin/python -m pip install -r requirements.txt

echo "Downloading the hand model..."
.venv/bin/python model.py

echo
read -r -p "Download the HaGRID sample for the gesture evaluation (about 1 GB)? [y/N] " HAGRID || HAGRID=""
if [[ "$HAGRID" == [yY] ]]; then
    .venv/bin/python setup_hagrid.py
fi

echo "Setup complete."