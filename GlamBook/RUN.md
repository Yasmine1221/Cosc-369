# GlamBook setup
Python 3.10+ required. In a terminal inside this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export ADMIN_PASSWORD='choose-your-own-demo-password'
python app.py
```
Open http://127.0.0.1:5000 (in Codespaces, open forwarded port 5000). Admin uses the password you set. SQLite creates glambook.db automatically. Each service uses a fixed one-hour slot; one salon chair is modeled. A private booking reference allows lookup and cancellation without accounts. Use fictional customer data only. This is a local classroom prototype, not production-ready. Do not publish the database or secrets. For automated tests run `python -m unittest -v test_app`.
