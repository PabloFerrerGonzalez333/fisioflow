# Suggested Kaggle submission text

## Title

FisioFlow Agents: Safe AI Intake and Workflow Assistant for Physiotherapy Clinics

## Short description

A multi-agent assistant that helps physiotherapy clinics transform patient intake into a safe, traceable workflow: anonymisation, red-flag screening, service routing, admin task generation, patient messaging and final quality review.

## Track

Agents for Business

## Problem statement

Small multidisciplinary clinics receive patient intakes through forms, calls and messages. Staff must quickly decide whether routine booking is safe, what service should see the patient first, what information is missing and what message should be sent to the patient. This is repetitive, time-consuming and safety-sensitive.

## Solution

FisioFlow Agents uses five specialised agents:

- Intake Agent: anonymises and summarises intake.
- Safety Gate Agent: screens for red flags and blocks routine care planning when needed.
- Care Pathway Agent: routes the patient and drafts first-session planning support.
- Admin Workflow Agent: creates clinic tasks and a patient message.
- Quality Reviewer Agent: checks privacy, safety and unsafe claims.

The system outputs a Markdown report and a JSON trace for human review. It supports optional Gemini generation, but also runs with deterministic fallback for reproducibility.

## What to paste as repository link

Paste your GitHub repository link after uploading this codebase.

## What to paste as video link

Paste your YouTube demo link after recording the 2-minute demo using `VIDEO_SCRIPT.md`.
