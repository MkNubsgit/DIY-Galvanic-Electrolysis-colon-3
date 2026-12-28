set -e
cd "$(dirname "$0")"
python3 make_revd.py 2>&1 | grep -v -i warn
python3 export_dsn.py 2>&1 | grep -v Warn
rm -f board.ses
timeout 1500 xvfb-run -a java -jar ${FREEROUTING:-freerouting.jar} -de board.dsn -do board.ses -mp ${PASSES:-60} -mt 1 -oit ${OIT:-3} > fr.log 2>&1 || true
grep -E "completed|unrouted" fr.log | tail -3
python3 import_ses.py 2>&1 | grep -v Warn
