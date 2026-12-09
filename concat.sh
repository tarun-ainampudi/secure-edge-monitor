#!/bin/bash
> project.txt
for i in $(find . \( -name '*.py' -o -name '*.js' -o -name '*.css' -o -name '*.html' \) -maxdepth 3 2>/dev/null); do
    python3 -c "print('=' * 100)" >> project.txt;
    echo $i >> project.txt;
    python3 -c "print('=' * 100)" >> project.txt;
    cat $i >> project.txt;
    python3 -c "print('=' * 100)" >> project.txt;
    echo >> project.txt;
done
