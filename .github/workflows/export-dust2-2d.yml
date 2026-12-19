name: Diagnose Dust2 geometry

on:
  workflow_dispatch:

jobs:
  diagnose:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Run diagnostic
        run: python3 export_dust2_2d.py

      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: dust2-geometry-diagnostic
          path: out/geometry_diagnostic.txt
          if-no-files-found: error
