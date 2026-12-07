# Cross-team work

One story, one root per repo, under one project. Each repo has its own `project/<slug>` branch if
it uses one. What joins the roots is the contract.

## The contract

A Linear **document on the story** (API, manifest or schema) that the people on both sides keep as
the shared source for what the frontend and backend build. It is a **living document**: either
side drafts it, both revise it as they learn, and it carries no agreement line and no sign-off. A
change one side needs is written into it, not settled in a side channel. It is not an issue: no
state, no branch. Changing it is not a scope change. When more than one story depends on it, it
moves to a project document and every story links it.

It is a **completion gate, not a start gate**. Frontend and backend roots both start before the
contract is complete. Neither is Done until the contract describes what the root built and is
linked on the root PR. When the contract cannot be written yet, the unknown is a spike beside the
roots, not a blocked root.

## Sequence for a story with frontend and backend roots

1. Contract drafted and linked on the story. Both sides revise it as they build.
2. The frontend builds against mocks generated from the contract. It does not run the backend
   locally to test flows or the contract.
3. The backend root merges into the project branch and runs on a shared test environment.
4. The frontend generates its client against that environment, drops the mocks, and closes its
   root.
5. Release per repo.

Contract-independent work starts at once. Do not wait on step 1 for it.

Where possible, give each project branch its own preview environment. Without one, a backend that
only runs on the author's machine does not meet the Done bar. A CI gate that checks the API spec
should compare against the environment the branch targets, and against production only on `main`.

## Breaking a contract

Follow backward compatibility in [SKILL.md](SKILL.md): flag the break and wait for confirmation.
Once confirmed, the project lead lists every consumer on the story before the break lands.

## Ordering and integration

Dependencies between roots are Linear **blocking relations**, set by the people who own the roots.
Use prose on the story only when a relation cannot express it.

Before the project merge, the project lead runs the project branches together on a shared test
environment. After the merge, one issue, "end-to-end check", is owned by the project lead. Do not
release without it.
