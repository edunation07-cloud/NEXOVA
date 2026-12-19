# I Put Hindsight Behind a Provider-Neutral Memory Interface

The interesting part of adding memory to a content agent was deciding what the agent should believe. During an EcoGlow test, the workflow could save brand information, recall it, and generate a social post. A later draft still introduced product and sustainability claims the user had asked it to avoid. The memory connection was working. The interpretation of what came back needed work.

I worked on NEXOVA's backend, architecture, and design. The boundary I focused on was the one between the content agent and its memory provider. It gave me a place to inspect what was stored, what was recalled, and what reached the model. It also made the limits of that boundary easier to see.

## The backend shape

NEXOVA is a marketing workspace. In Content Studio, a user enters a brand name, audience, tone, preferred style, and things to avoid. A separate request supplies a content brief. The backend recalls context, asks Groq for a draft, and returns both the draft and the retrieved evidence. The user can then approve the draft or submit feedback for a later request.

The frontend submits these actions to FastAPI routes in `backend/app/api/routes.py`. The routes create a `MarketingContentAgent` from `backend/app/agents/marketing_content.py`. Memory operations go through a small contract in `backend/app/memory/interface.py`. The current implementation lives in `backend/app/memory/hindsight.py`.

![NEXOVA architecture connecting the Next.js frontend, FastAPI backend, Hindsight, and Groq](docs/article-architecture.png)

*NEXOVA architecture showing the frontend, backend, memory service, and content generation path.*

## A contract small enough to inspect

The interface uses Python's `Protocol`. Its methods describe the operations the agent needs. Here is the contract from `backend/app/memory/interface.py`.

```python
class MemoryService(Protocol):
    """Provider-neutral contract implemented by configured memory providers."""

    async def remember(self, *, namespace: str, content: str, metadata: dict[str, str] | None = None) -> str | None:
        """Store a memory; return an operation ID when the provider supplies one."""
        ...

    async def recall(self, *, namespace: str, query: str, limit: int = 10) -> list[dict[str, object]]:
        """Retrieve relevant memories in a provider-neutral representation."""
        ...
```

I wanted the agent to express intent in application terms. The namespace is passed as brand context; it is not a hard isolation boundary. Content and metadata describe a write. A query and limit describe a read. The protocol says nothing about a Hindsight bank or SDK client.

Structural typing lets compatible methods satisfy the protocol without inheritance. Tests inject a memory double. A second real provider would still need an adapter and wiring.

## Adapting the Hindsight SDK

The [Hindsight repository](https://github.com/vectorize-io/hindsight) and [project site](https://hindsight.vectorize.io/) provide the provider's code and documentation. For broader context, its explanation of [agent memory](https://vectorize.io/what-is-agent-memory) discusses retaining and recalling information across interactions.

`HindsightMemoryService` creates the SDK client from configuration. Its `remember()` method passes the bank ID, content, namespace context, and metadata to `retain()`. It checks the returned success indicator when one is present and returns the operation ID when available.

The application contract is asynchronous. The adapter calls the synchronous SDK through `asyncio.to_thread()`. The recall call in `backend/app/memory/hindsight.py` looks like this.

```python
            result = await asyncio.to_thread(
                client.recall,
                bank_id=self._settings.hindsight_bank_id,
                query=f"{query}\nRelevant NEXOVA namespace: {namespace}",
            )
```

The adapter then maps each result into a dictionary containing its ID, text, type, and context. It slices the results locally to honor the requested limit. This was a useful compatibility detail after the installed SDK rejected a `limit` argument on recall.

Missing configuration or an unavailable SDK produces a `MemoryServiceError`. Provider exceptions during retain and recall are converted to application errors with short messages. The adapter also attempts to close the client after each operation. A successful return reflects what the adapter observed from the SDK; it does not independently prove long-term durability.

## Choosing the provider at the API boundary

The API constructs the concrete adapter in `backend/app/api/routes.py`.

```python
def _agent() -> MarketingContentAgent:
    settings = get_settings()
    return MarketingContentAgent(HindsightMemoryService(settings), settings)
```

The agent's constructor accepts a `MemoryService` and stores it as `self._memory`. That is the connection point. A route can select Hindsight while the agent calls `remember()` and `recall()` through the contract. Tests can supply a different object without constructing a Hindsight client.

The composition function makes the provider choice visible in one place. The repository has no runtime provider registry.

## From brand input to a later request

`MarketingContentAgent.save_brand()` formats the fields from the brand form and calls `remember()` with a namespace such as `brand:ecoglow` and a `brand_identity` record type in metadata. The API returns a retention status after the call completes. If the memory service raises an error, the route responds with a service unavailable error.

`retain_feedback()` writes user feedback through the same interface. The current code keeps the feedback and approval status while excluding the generated draft from the retained content. Approval is described as acceptance of style, with no factual verification implied.

On a later generation request, `generate()` asks for brand identity, feedback, corrections, and restrictions relevant to the brief. It requests up to six results through the interface. If recall fails or returns no usable evidence, generation stops.

![Content Studio showing the EcoGlow brand form, content brief, and service status](docs/article-content-studo-1.png)

*Content Studio shows the brand input and a separate content brief alongside the status of completed operations.*

## What reaches Groq

The agent labels recalled text before constructing the prompt. A recognized brand profile prefix becomes a trusted profile label. A recognized feedback prefix becomes a feedback label. Other text receives an unverified memory label. These are conventions based on text content. They provide no independent proof of who wrote a record.

The system message tells the model to prioritize explicit restrictions and recent corrections, preserve approved writing preferences, and avoid unsupported product claims. The user message includes the brief and labeled evidence. This excerpt from `backend/app/agents/marketing_content.py` shows the evidence entering the request.
Code excerpt: Adding recalled Hindsight evidence to the Groq user message
```python
                    {
                        "role": "user",
                        "content": (
                            f"Brief: {brief}\n\n"
                            "Recalled Hindsight evidence, including saved feedback and restrictions. Apply "
                            "the feedback as constraints before drafting; do not turn unsupported details "
                            f"into claims:\n{evidence}"
                        ),
                    },
```

The response contains the draft and the original recalled memories. Content Studio displays the latter under Memories used. That gives the user a way to inspect what was supplied to the model. It cannot establish which individual sentence caused a particular phrase in the draft.

## The EcoGlow correction

In the live EcoGlow workflow, brand retention and recall worked, Groq returned nonempty content, and the interface displayed recalled evidence. Feedback retention and subsequent recall were also tested. The problematic behavior was that a later generation still introduced unsupported product and sustainability claims after the user had submitted a restriction.

The before state gave recalled context broad permission to support claims. Older memories could include statements about plant-based ingredients or eco-friendly packaging. A model receiving those statements alongside a correction could still use them as facts.

The code now distinguishes profile text, feedback, and unverified memories in the prompt. It explicitly asks the model to omit unsupported ingredients, certifications, discounts, specifications, promotional codes, and environmental claims. Retained feedback no longer includes the generated draft, reducing one route by which an unsupported statement could return as apparent context.

The after state here describes the implemented prompt and retention behavior. I have no measured post-change claim violation rate to report. The automated tests inspect request construction, including conflicting memory examples. A passing test cannot tell us whether a live model will always follow the instructions.

![Content Studio showing an EcoGlow recommendation and recalled Hindsight feedback under Memories used](docs/article-content-studio-2.png)

*The recommendation appears beside recalled Hindsight evidence, including the user's restrictions on unsupported claims.*

## Four lessons I would reuse

1. **Put the provider choice at the composition boundary.** The API wiring makes the dependency visible. The agent tests can exercise the workflow through the same contract.
2. **Translate provider behavior explicitly.** Threading synchronous SDK calls and applying the result limit locally are adapter responsibilities. A strict SDK double helped catch an unsupported argument.
3. **Separate retrieval from authority.** A retrieved statement can be relevant and still be unverified. Feedback about tone or approval of a draft does not validate its product claims.
4. **Show the evidence and test the request.** Returning recalled text makes the workflow inspectable. Tests can check that restrictions reach the prompt and that failures stop generation. Live checks answer a separate question about the actual services.

## Where I would go next

The namespace is included in Hindsight context and recall queries. The adapter does not enforce a hard filter on returned results, so this is no guarantee of tenant isolation. Recall relevance also determines which corrections appear among the six results.

The current labels rely on text prefixes, and the agent does not independently establish provenance or sort corrections by an authoritative timestamp. I would next preserve structured source and time information where the provider supports it, then enforce brand scoping at the retrieval boundary. I would also evaluate a separate claim validation step before returning a draft.

The tests use doubles for Hindsight and Groq. They check request construction and response handling. The live checks establish that the configured services worked during those checks. Neither establishes factual correctness for every post.
