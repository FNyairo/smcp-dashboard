# SMCP assessment on cPanel

Made by the `pack` command in the project's `webapp` folder. Program files only: no transcripts,
recordings, accounts or keys. Data lives in the folder named by `SMCP_DATA_DIR`, outside this one.

To update the server after a change to this branch, in cPanel's Terminal:

    cd ~/smcp-app && git pull && ~/virtualenv/smcp-app/3.11/bin/pip install -q -r requirements.txt && touch tmp/restart.txt

`webapp/.env` (settings and the Gemini key) and the data folder are not in Git and stay as they are.
