# The Bunny B1: Powered by SmolLM2

This is a demo to celebrate the release of [the `SmolLM2-1.7B` model](https://huggingface.co/collections/HuggingFaceTB/smollm2-6723884218bcda64b34d7db9) from Hugging Face 🤗!

Ever want to have a natural language interface to local apps? The Bunny B1 demonstrates how to combine the power of SmolLM2 with structured generation using [Outlines](https://github.com/dottxt-ai/outlines) to be able to map natural language requests to calls to applications, even on smaller devices.

Here's a look at the demo in action:

![Bunny B1](./demo.gif)

## Setting up the environment

Install the required libraries using:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The demo runs the model through [MLX](https://github.com/ml-explore/mlx-lm) on Apple
Silicon and through transformers everywhere else. MLX only publishes wheels for macOS
on arm64, so `mlx-lm` is installed on those machines only and the backend is picked
automatically at startup — there is nothing to configure.

## Running the demo

To start the demo, run the following command:

```bash
python3 ./src/app.py
```

The demo provides an interface for natural language interaction with a mobile device. You can provide natural language commands and the model will choose one of the following actions:

- Send a text message
- Order a food delivery
- Order a ride
- Get the weather

To add a new function you can edit `functions.json` and follow the pattern you'll find in the examples.

## Good Test Examples:

"I'd like to order two coffees from starbucks"

"I need a ride to SEATAC terminal A"

"What's the weather in san francisco today?"

"Text Remi and tell him the project is looking good"

## Customizing

The `constants.py` file holds the model used by each backend along with the device
passed to transformers. It defaults to `SmolLM2-1.7B-Instruct`; swapping both model
constants for their `135M` equivalents gives you much faster (and much less accurate)
answers, which is handy when you are running on CPU.
