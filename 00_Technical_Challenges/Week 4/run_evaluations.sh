#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -e

RETRIEVERS=(
    "dense"
    "bm25"
    "hybrid"
    "rerank"
)

QUESTIONS=(
    "how can I get better quality rest at night?"
    "what does DOMS mean?"
    "how much water should I drink?"
    "a gentle knee-friendly workout to start with"
)

echo "" 
echo "================================================================="
echo "RETRIEVER : $retriever COMPARE"
echo "Running command: uv run python -m coach_retrieval compare"
echo "================================================================="
uv run python -m coach_retrieval compare
echo ""

for retriever in "${RETRIEVERS[@]}"; do
    echo ""
    echo "================================================================="
    echo "RETRIEVER : $retriever EVAL"
    echo "Running command: uv run python -m coach_retrieval eval --retriever $retriever"
    echo "================================================================="    
    uv run python -m coach_retrieval eval --retriever "$retriever"
    echo ""
done

for question in "${QUESTIONS[@]}"; do
    for retriever in "${RETRIEVERS[@]}"; do
        echo ""
        echo "================================================================="
        echo "RETRIEVER : $retriever"
        echo "QUESTION  : $question"
        echo "Running command: uv run python -m coach_retrieval ask $question --retriever $retriever"
        echo "================================================================="
        uv run python -m coach_retrieval ask "$question" --retriever "$retriever"
        echo ""
    done
done
