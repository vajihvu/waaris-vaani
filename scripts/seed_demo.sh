#!/usr/bin/env bash
# seed_demo.sh — creates a pre-populated Sample 1 case on http://localhost:3000
# and prints the direct URL for demo recording.
set -euo pipefail

BASE="http://localhost:3000/api"

CASE_JSON=$(curl -fs -X POST "${BASE}/cases" \
  -H "Content-Type: application/json" \
  -d '{"speaker_relation":"patni","deceased_name":"Ramlal","consent_given":true}')

CASE_ID=$(python3 -c "import sys,json; print(json.loads(sys.argv[1])['id'])" "$CASE_JSON")

curl -fs -X POST "${BASE}/cases/${CASE_ID}/transcripts" \
  -H "Content-Type: application/json" \
  -d '{"text":"Mere pati Ramlal ji guzar gaye. Do bete, Suresh aur Mahesh, ek beti Geeta, uski shaadi Kanpur mein hui. Saas abhi hain.","source":"sample"}' > /dev/null

echo "Demo case ready: http://localhost:3000/case/${CASE_ID}"
echo "Or open the presenter panel: http://localhost:3000/demo"
