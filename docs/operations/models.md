---
sources: [components/runewright-models, components/runewright-core/src/runewright/models, runewright_app/worker.py]
---

# Models

An administrator decides which language models people can use. A person chooses one of them when they start an analysis.

There is no model after the installation, and nobody can start an analysis until you add one.

## Add a model

1. Sign in as an administrator, open the menu of your account and click "Models". The address of the page is `/admin/models`.
2. Click "Add a model" and choose the service. For models of Anthropic and OpenAI, also choose where they run: at the company itself or in a cloud.
3. Enter the name of the model exactly as the service has it.
4. Enter the other fields that the service needs. The table below lists them.
5. Click "Add a model".

The app checks what you enter without a request to the service. A wrong key or a model that the service does not have only shows up in the first run. The run then stops and says what the service has answered.

To stop offering a model, turn off "Offered". A run that is already waiting or paused can then no longer use this model either. If you remove a model, its key is deleted too. Finished runs keep their results.

## Services

In the dialog, "OpenAI on Azure" is the service "OpenAI" that runs on "Azure". The same applies to the other rows with "on". For OpenAI on AWS, choose the service "AWS".

| Service | You also enter | Variable for the key |
|---|---|---|
| Anthropic | | `ANTHROPIC_API_KEY` |
| OpenAI | | `OPENAI_API_KEY` |
| OpenRouter | | `OPENROUTER_API_KEY` |
| OpenAI on Azure | Name of the resource. The name of the model is the name of your deployment. | `AZURE_OPENAI_API_KEY` |
| Anthropic on Azure | Name of the resource. The name of the model is the name of your deployment. | `ANTHROPIC_FOUNDRY_API_KEY` |
| Anthropic on AWS | Region | `AWS_BEARER_TOKEN_BEDROCK` |
| AWS | Region | `AWS_BEARER_TOKEN_BEDROCK` |
| OpenAI on Google Cloud | Project ID and region | `GOOGLE_APPLICATION_CREDENTIALS` |
| Anthropic on Google Cloud | Project ID and region | `GOOGLE_APPLICATION_CREDENTIALS` |
| Ollama | Address of the server | |
| OpenAI-compatible | Address of the server | |

- **Azure.** The app signs in with a key of the resource. It cannot sign in with Microsoft Entra ID.
- **AWS.** The app signs in with an [API key for Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys.md). It cannot use an IAM role. The service "AWS" is for all models on Amazon Bedrock that support the Converse API, e.g., of NVIDIA, OpenAI, Mistral or Amazon. Enter the name for the endpoint `bedrock-runtime`, e.g., `openai.gpt-oss-120b-1:0`. For Claude, use "Anthropic on AWS", which keeps the text in the region you enter. With a name that starts with a geography or `global`, e.g., `eu.anthropic.claude-haiku-5-5`, AWS can also process the text in other regions.
- **Nemotron on AWS.** For Nemotron Nano 3 30B, choose "AWS", enter the model `nvidia.nemotron-nano-3-30b` and a region, e.g., `eu-central-1`. The [model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-nvidia-nemotron-nano-3-30b.html) lists the regions. AWS limits an answer of this model to 8K tokens. The list price is known, so you can leave the prices empty.
- **Google Cloud.** The key is the whole JSON file of a service account. Without a key, the app uses the sign-in of the server, e.g., the service account of the machine. For the OpenAI models, use the region `global`, because [Google lists gpt-oss 120B only there](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/maas/openai).
- **OpenAI-compatible.** This is any other server with the interface of OpenAI, e.g., llama.cpp. It must support structured output, which means `response_format` with a JSON schema.

## Keys

You can enter the key on the page or set the variable on the server. A key from the page is used first.

The app encrypts a key from the page with the secret `run-db-encryption-key`, so this [secret](configuration.md#secrets) must exist. The page never shows a stored key again. If you change the service, the address or the resource of a model, the app deletes the stored key, because it belongs to the old service. Enter the new key together with the change.

A variable must be set for the app and also for the [worker](deployment.md#the-worker), if you run the worker as a service of its own. The table on the page says when a variable is missing.

## Prices

The app needs the price of a model for the estimate in the dialog "New analysis" and for the cost limit of a run.

- If you leave both prices empty, the app uses the list price from the library [genai-prices](https://github.com/pydantic/genai-prices).
- If there is no list price for the model, you must enter both prices. This is usually the case for a deployment on Azure with a name of its own.
- If you have a contract with other prices, enter them. They replace the list price.
- A model on your own computer is free, unless you enter prices.

Enter both prices in dollars for one million tokens. The first price is for the text that the model reads, and the second is for the text that it writes.

A run uses the prices that are set when the worker starts it or continues it.

## Models on your own computers

A project whose documents must stay with you only offers models on your own computers. The app checks this again when the run starts.

With Ollama, start the server and download a model first:

```bash
ollama pull gemma3:12b
```

Then add the model with the service "Ollama". The address `http://localhost:11434/v1` is already there. The field for the name suggests the models that the server has installed. Models that Ollama runs in its cloud are not suggested. If you enter one of them, the app treats it as a hosted model.

If the app runs in a container, `localhost` is the container itself. Enter the name of the computer that runs Ollama, and add this name to the setting `app.runs.local_hosts`:

```yaml
app:
  runs:
    local_hosts: [models.example.internal]
    passages_at_once: 1
```

The app treats every address that is not in this list as a hosted service, and it only accepts such an address with `https`.

Many of these servers answer one request after the other. Then a higher value of `passages_at_once` only makes the requests wait. Set the context length of the server to at least 16,384 tokens, because a shorter one cuts off long requests.
