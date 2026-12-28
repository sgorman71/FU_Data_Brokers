# Working in this fork

- Keep fixes for jsanderstechnologies/FU_Data_Brokers separate from fork automation and deployment settings.
- The wrapper lives in app/. Clone gary23w/f-ck_data_brokers into ignored upstream/ for local tests. Never edit that checkout to patch this wrapper.
- Use synthetic profiles and temporary storage. Never commit live data, mail credentials, or .env files. Never send real mail during testing.
- With the README dependencies available, run `python -m unittest discover -s tests -v`, `node --check app/static/app.js`, and `docker compose config --quiet`. GitHub Actions also runs a Docker smoke test.
- Keep the /data mount stable. Preserve existing profile fields and request history. Resolve sync conflicts manually without force pushing.
