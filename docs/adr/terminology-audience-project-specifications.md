---
tags:
  - decision
status: accepted
created: 2026-10-29
revised: 2026-12-07
index: "[Architecture decisions](docs/adr/_index.md)"
aliases:
  - Terminology, audience and project specifications
---
# Terminology, audience and project specifications

> [!WARNING] Amended
> On 2026-11-02, the decision of `geonexus` on [designation and typography](https://github.com/esther-poniatowski/geonexus/blob/584a14f134e7b6231eeae31518622439acf10d00/docs/_decisions/designation-and-typography.md) moves the mechanism of the glossary to Onomasia, the designation tool, keeps the audience in `ekthesis` without its register, and replaces the binding record of a project by binding keys resolved by Anagraphe.
>
> On 2026-12-06, the sections below state the amended decision: Onomasia owns glossaries, as the [decision on glossaries](glossaries.md#^glossary-owner) states, `ekthesis` owns the audience specification without its register, and a project names its glossary, its notation and its audiences by binding keys that Anagraphe resolves. The options weighed keep the options of the first decision, and add the option that the amendment takes.
>
> On 2026-12-07, the sections below also state the identity of a project without `repository.yml`, which decision D3 of the repair of the tool boundaries of `geonexus` retires, as [ADR 0006 of Anagraphe](https://github.com/esther-poniatowski/anagraphe/blob/main/docs/adr/0006-logical-targets.md) records: Anagraphe derives the identifier of a repository from the name of its remote `origin`, else from the name of its folder, and reads an override and the retired identifiers in `anagraphe.yml`. The options weighed keep the wording of the first decision.

> [!QUESTION] Goal: which tool provides the mechanisms of glossaries, audience specifications and project specifications, and which repository holds their instances?

A project names its concepts in a glossary. Its project specification binds its glossary, its notation and its audiences. Each exposition of the project calibrates its claims, its terminology and its level of technicity against the audiences named by its record. `geonexus` declares these records with schemas of its own, and checks them with a checker of its own. The [decision of `gnomon` on terminology, audience and project specifications](https://github.com/esther-poniatowski/gnomon/blob/ac7816bf9c51630d5024d4c00d1c882a0df833f6/docs/adr/terminology-audience-project-specifications.md) first gave these mechanisms to `gnomon`. Two later decisions change that assignment: the decision of `gnomon` on its scope moves glossaries and audiences to `ekthesis`, and the decision of `geonexus` on [tool roles](https://github.com/esther-poniatowski/geonexus/blob/827474dca64daef110b9d7fe36a4127c2b32b167/docs/_decisions/tool-roles.md) divides the project specification. The first version of the present decision then gave glossaries, audiences and the binding of a project to `ekthesis`, before the decision on designation and typography moved the glossary to Onomasia and the binding to Anagraphe.

## Decision

The records that serve the presentation of a project have three owners. The owner of each record type holds its contract and the checks of its records, and a consumer instantiates the records of its projects and of its audiences.

- a **glossary** names the concepts of a project, and belongs to Onomasia, the designation tool, as the [decision on glossaries](glossaries.md#^glossary-owner) states;
- an **audience** specification records the knowledge and the skills of a readership, without a register, and belongs to `ekthesis`, as the [decision on audiences](audiences.md) states;
- the **binding** of a text names its glossary, its notation and its audiences by binding keys, which Anagraphe resolves along the directory chain, in place of a binding record.

The project specification divides among three owners:

- the questions and the goals of a project form a research root record of `gnomon`;
- the binding of a project becomes the binding keys that Anagraphe resolves;
- the identity of the project is the identity of its repository, which Anagraphe derives from the name of its remote `origin`, else from the name of its folder, with an override and the retired identifiers in `anagraphe.yml`.

The record of an exposition names its audience and its glossary by logical targets, and Onomasia checks the terms of a text against its glossary and its audiences. ^owners

## Constraints that decide the owner

- **Glossaries, audiences and bindings serve the presentation only.** A glossary names concepts for readers, an audience calibrates an exposition, and a binding selects the glossary, the notation and the audiences of a project. No inquiry needs these records to state, establish or check its content.
- **One symbol has one declaration.** The notation of `gnomon` refers to the inquiry records for their symbols. If the binding of a project restated those symbols, it would hold a second copy. The [single field per fact](https://github.com/esther-poniatowski/gnomon/blob/ac7816bf9c51630d5024d4c00d1c882a0df833f6/docs/adr/single-field-per-fact.md) excludes that copy. Therefore, the binding names the notation and holds no symbol.
- **One question has one record.** If the binding of a project listed the questions of its scope, it would restate the question records. Therefore, those questions form the research root record of `gnomon`.
- **One tool matches the forms of a text.** Under the decision on designation and typography, the names of a concept and their forms belong to Onomasia, so the glossary and the check of the terms of a text lie there.
- **A reference does not transfer ownership.** A record of another field may name an instance, such as a contact profile naming the audiences that include a researcher. That reference leaves the mechanism of audiences with `ekthesis`, and the contact profile with its own owner.
- **A consumer defines no schema.** Under the decision on tool roles, `geonexus` keeps only the policy and the content of the consumer. Therefore, the project specification cannot remain a schema of the consumer.

## Options weighed

| Option | Benefit | Reason it is not taken alone |
| ------ | ------- | ---------------------------- |
| Each consumer keeps its own mechanisms | Each research vault adapts its schemas freely | Every vault restates the same schemas and checks, and the consumer defines schemas |
| `gnomon` provides the mechanisms, and consumers hold the instances | One owner for the schemas and the checks, beside the research records | Then, an exposition without research records depends on `gnomon` |
| One project specification, owned by a tool of its own | One record describes a project | The record joins the content of an inquiry, the choices of presentation and the identity of a repository; these three parts change for different reasons |
| `ekthesis` provides the glossary, the audience and the binding of a project; the questions and goals go to `gnomon`; the identity stays in `repository.yml` | Each part has the owner whose work needs it | A project is described by three records, and `ekthesis` would keep the forms of a text, which the decision on designation and typography gives to Onomasia |
| Onomasia provides the glossary, `ekthesis` the audience, and Anagraphe resolves the binding keys of a project; the questions and goals go to `gnomon`; the identity is the identity of the repository | Each concern has the tool whose work needs it: the names of a concept belong to the designation tool, and the resolution of a binding to the tool that resolves records | No single record lists the bindings of a project, since each key binds the texts of its folder |

The first version of this decision took the fourth option. The amendment takes the last option.

## Consequences

- The glossary takes the contract `onomasia:glossary` of Onomasia, and the audience the contract `ekthesis:audience` of `ekthesis`. No contract of a binding record remains, since Anagraphe resolves the binding keys. These contracts replace the schemas of `geonexus`, in the order of extraction set by the decision on tool roles. The checks of a glossary, such as its imports, conflicts and aliases, move to Onomasia; the check of cycles among the parents of an audience stays in `ekthesis`, under the rule `acyclic-parents`, and Anagraphe checks the logical targets between records.
- The project specification of each standalone project migrates into the research root record of `gnomon` and the binding keys of the project, and the identity of the project is the derived identity of its repository, so no `repository.yml` remains.
- The decisions of `geonexus` on [notations separate from glossaries](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/notations-separate-from-glossaries.md), [namespaced imports](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/namespaced-imports.md), [consumer-side glossary binding](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/consumer-side-glossary-binding.md), [context-dependent usage](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/context-dependent-usage.md), [audience-agnostic glossaries](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/audience-agnostic-glossaries.md), [audience knowledge by reference](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/audience-knowledge-by-reference.md), [audience subtypes](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/audience-subtypes.md) and [project specifications](https://github.com/esther-poniatowski/geonexus/blob/42d8a238991105b3c1640a69d5bfe27c8db703e0/docs/_decisions/project-specifications.md) supply the first statement of these mechanisms.
