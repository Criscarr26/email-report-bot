# Contributing

1. Create a branch from `main`.
2. Install the development dependencies: `pip install -r requirements-dev.txt`.
3. Make the change and add a test for it. Tests must not need a real mailbox: use the local servers in
   `tests/servers.py`.
4. Run `python -m pytest -q` and `python demo.py`.
5. Open a pull request that explains the problem and how you checked the fix.

Use only fictional messages and reserved domains (`example.com`, `example.edu`) in tests and documentation. Never
attach a real report or a `.env` file.
