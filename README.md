# SEC Analyst

Multi-agent financial document analysis system powered by LangGraph, 
SEC EDGAR API, and GPT-4o.

## What it does
Enter a stock ticker and question. Six specialized agents fetch SEC filings,
process them, retrieve relevant passages, synthesize a grounded answer,
and evaluate faithfulness using RAGAS.

## Stack
FastAPI · LangGraph · ChromaDB · PostgreSQL · Redis · OpenAI · Docker

## Local Setup
cp .env.example .env
docker compose up --build

## Live Demo
secanalyst.saichethanreddy.com