# AI Fundamentals for Agent-Assisted Coding

## 1. What is AI actually doing?

**Key idea:** AI is not thinking like a human.

It is predicting the most likely next piece of information based on patterns it has learned from vast amounts of data.

Analogy:

> An exceptionally well-read assistant who is very good at recognising patterns and generating useful responses.

---

## 2. What is an LLM?

**LLM = Large Language Model**

This is the AI's "brain".

Examples:

- GPT
- Claude
- Gemini
- Qwen
- Llama

An LLM is the thing that:

- reasons
- writes
- answers questions
- generates code
- follows instructions

By itself, a model knows nothing about:

- your project
- your files
- your current task
- your business

It only knows what is inside the model and whatever context you give it.

---

## 3. Frontier Models vs Open-Weight Models

Not all AI models are distributed in the same way.

### Frontier Models

These are the large, cutting-edge models operated by major AI companies.

Examples:

- GPT
- Claude
- Gemini

You typically access them through a service over the internet.

The company runs the model for you.

Benefits:

- strongest performance
- latest capabilities
- regularly updated

Trade-offs:

- requires internet access
- usage costs
- less control

### Open-Weight Models

These are models whose weights are publicly released and can be downloaded and run yourself.

Examples:

- Llama
- Qwen
- Mistral

Benefits:

- can run locally
- greater privacy
- more control
- often lower long-term cost

Trade-offs:

- need suitable hardware
- setup is your responsibility
- usually trail frontier models slightly

A useful analogy:

> Frontier models are like hiring a world-class chauffeur.
>
> Open-weight models are like owning the car yourself.

---

## 4. What is Inference?

**Inference is the act of running a model to produce an answer.**

When you ask:

> "Write a Python function"

The model performs inference.

Training creates the model.

Inference uses the model.

Most users never train a model.

They only perform inference.

---

## 5. Running Models: Cloud and Local Inference

A model is just a set of files and mathematics.

Something has to actually run it.

This is where inference platforms and engines come in.

### Cloud Inference

For frontier models, someone else usually runs the model.

Examples:

- ChatGPT runs GPT models
- Claude runs Claude models
- Gemini runs Gemini models

You send a request.

Their servers perform inference.

They return the result.

Analogy:

> Like using electricity from the grid. The power station exists somewhere else.

### Local Inference

For open-weight models, you can run the model on your own hardware.

This is where tools such as:

- Ollama
- LM Studio
- llama.cpp
- vLLM

come in.

These are not the AI model itself.

They are the software that loads and runs the model.

Analogy:

> The model is the book.
>
> The inference engine is the person reading the book and answering questions from it.

Different engines have different goals:

- easy setup
- better performance
- lower memory usage
- support for larger models
- server deployment

---

## 6. Context

Perhaps the single most important concept in practical AI.

**Context is everything the AI can currently see.**

May include:

- chat history
- source code
- project files
- screenshots
- documentation
- web pages

Analogy:

> Context is the AI's desk. If it isn't on the desk, the AI can't see it.

When people say:

> "The AI is stupid"

The real problem is often:

> "The AI didn't have the information it needed."

---

## 7. Prompts

A prompt is simply:

- instructions
- information
- goals

Examples:

Bad:

> Write some code.

Better:

> Create a Flask web application that runs on Windows and stores data in SQLite.

A useful lesson:

> Better context is usually more important than better prompting.

---

## 8. Tools

Without tools, an AI can only generate responses.

With tools, it can:

- search the web
- read files
- execute code
- call APIs
- query databases
- run tests

Analogy:

> A model without tools can advise.
>
> A model with tools can act.

---

## 9. Agents

An agent is usually:

**LLM + Tools + Goal + Multi-step reasoning**

Instead of asking:

> "Write this function"

You ask:

> "Fix the build."

The agent may:

1. inspect logs
2. search code
3. edit files
4. run tests
5. retry
6. report results

all as part of a single task.

---

## 10. Agent Instructions

These are the standing rules the agent follows.

Examples:

- coding standards
- architecture rules
- testing requirements
- preferred technologies

Analogy:

> A prompt is today's assignment.
>
> Agent instructions are the employee handbook.

---

## 11. Skills

Skills are reusable capabilities.

Examples:

- code review
- creating documentation
- generating tests
- deployment planning
- debugging workflows

You can think of them as:

> Specialist procedures the agent knows how to perform.

---

## 12. Memory

Memory allows information to persist across sessions.

Examples:

- preferred coding style
- project structure
- team conventions
- recurring workflows

Without memory:

> Every conversation starts from scratch.

With memory:

> The agent gradually learns how you work.

---

## 13. Human-in-the-Loop

The AI is not replacing the human.

The human remains responsible for:

- goals
- priorities
- architecture
- validation
- final decisions

A good phrase for non-technical audiences:

> The AI is the mechanic. You're still the owner of the car.

---

## 14. The Agent-Assisted Coding Stack

```text
Human
  ↓
Goal
  ↓
Agent
  ↓
Instructions
  ↓
LLM
  ↓
Context
  ↓
Tools
  ↓
Code / Files / Systems
```

## Key Takeaways

1. The model provides intelligence.
2. Context provides knowledge.
3. Tools provide capability.

Everything else, including agents, is built from those three concepts.
