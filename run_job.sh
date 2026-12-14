#!/bin/bash
  cd /home/tony_scott/invest-assistant || exit 1
  set -a; . ./.env; set +a
  .venv/bin/python "src/$1" >> run.log 2>&1
