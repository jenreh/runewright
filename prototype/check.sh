#!/bin/zsh
# Repeats the whole check of one ontology. Unchanged steps come from the stored answers and cost nothing.
# ./check.sh [project] [ontology] [run folder]
cd "${0:A:h}" || exit 1
project=${1:-sick}
file=$(sed -n "s/^id: //p" projects/$project/project.yaml)
onto=${2:-../examples/$file.ontology.yaml}; run=${3:-runs/$project}
export PYTHONDONTWRITEBYTECODE=1 RUNEWRIGHT_CACHE=${RUNEWRIGHT_CACHE:-runs/cache} PYTHONWARNINGS=ignore
py=.venv/bin/python
$py extract.py $run $onto all 1 > $run/extract.log 2>&1 || { tail -5 $run/extract.log; exit 1 }
tail -1 $run/extract.log
$py load.py $run $onto > $run/answers.log 2>&1 || { tail -5 $run/answers.log; exit 1 }
grep -E "^(WRONG|edges that|\{'set|[0-9]+ of)" $run/answers.log | cut -c1-170
$py gaps.py $run $onto > $run/gaps.log 2>&1; head -1 $run/gaps.log
$py lists.py $run $onto AB > $run/lists.log 2>&1 || { tail -5 $run/lists.log; exit 1 }
grep ^TOTAL $run/lists.log
for set in $(grep -oE "^[a-z]+:" projects/$project/marked.yaml | tr -d : | tail -r); do
  part=$set; [[ $set == first ]] && part=final
  $py extract.py $run $onto $part 3 > $run/extract-$part.log 2>&1 && $py measure.py $run $part > $run/measure-$part.log 2>&1
  echo "\n$part"; grep limit $run/measure-$part.log
done
