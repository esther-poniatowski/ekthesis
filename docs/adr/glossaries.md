---
tags:
  - decision
status: accepted
created: 2026-10-31
revised: 2026-12-06
index: "[Architecture decisions](docs/adr/_index.md)"
aliases:
  - Glossaries
---
# Glossaries

> [!WARNING] Amended
> On 2026-11-02, the decision of `geonexus` on [designation and typography](https://github.com/esther-poniatowski/geonexus/blob/584a14f134e7b6231eeae31518622439acf10d00/docs/_decisions/designation-and-typography.md) moves glossaries, their checks and the binding of a text to its glossary to Onomasia, the designation tool; the binding becomes a key resolved by Anagraphe along the directory chain.
>
> On 2026-11-11, the decision of `geonexus` on [independent research and exposition](https://github.com/esther-poniatowski/geonexus/blob/269af033895ef4258724dfc779086d32826be631/docs/_decisions/independent-research-and-exposition.md) retires the research export. A reference to a concept is a relative link until Anagraphe publishes the form of a logical target, and no export admits a concept as a presented unit.
>
> On 2026-12-06, the sections below state the amended decision: Onomasia owns glossaries, and `ekthesis` names the glossary of an exposition by a logical target, as the researcher ruled on 2026-11-20 for every reference from one record to another. The options weighed keep the options of the first decision, and add the option of a glossary owned by `ekthesis`, which the amendment rejects.

> [!QUESTION] Goal: which tool owns glossaries, and how does the record of an exposition name the glossary that binds its text?

The [decision on terminology, audience and project specifications](terminology-audience-project-specifications.md) first gave the mechanism of glossaries to `ekthesis`. The [decision on glossary entries](concepts-glossaries-notations.md) fixes the content of an entry: the names of one concept, its forbidden forms with their audiences, and the imports that compose a glossary. The first version of the present decision settled three further points for `ekthesis`: the target of the reference from an entry to its concept, the binding of a glossary to an exposition, and the checks. When it was written, the project and audience schemas of `geonexus` referenced the glossary schema of `geonexus` by `$ref`.

## Decision

**Owner.** Onomasia owns glossaries: the contract of a glossary, the form of its entries, the reference from an entry to its concept, and the checks of a glossary and of the forms that a text uses. `ekthesis` defines no glossary contract, runs no rule on a glossary, and scans no text for a forbidden form. ^glossary-owner

**Reference to a concept.** The first version of this decision let each entry designate its concept by a reference to the unit that states the concept, such as a concept record of `gnomon`, a definition in a course or a page of documentation, with an optional gloss that restates that meaning for the audience of the glossary. The form of that reference now belongs to Onomasia. No export carries a concept, since the research export is retired. ^concept-reference

**Binding.** The record of an exposition names the glossary that binds its text by a logical target of Anagraphe, typed by `x-target-contract: ['onomasia:glossary']` and naming no unit, such as `{id: project-glossary}`, as the [decision on the argument record](argument-record.md#^record) states. No rule of `ekthesis` reads the glossary record, so the entry names no version of the contract. When the record names no glossary, the glossary that binds the text is chosen by Onomasia, through the key that Anagraphe resolves along the directory chain. ^binding

**Checks.** `ekthesis check` validates the form of the target of the glossary. Anagraphe checks that the target names a record of the contract `onomasia:glossary`, and Onomasia checks the glossary and the forms that a text uses. ^glossary-checks

## Constraints that decide the form

- **One tool owns each concern.** Under the decision of `geonexus` on [tool roles](https://github.com/esther-poniatowski/geonexus/blob/827474dca64daef110b9d7fe36a4127c2b32b167/docs/_decisions/tool-roles.md), a tool keeps no copy of a concern of another tool. The decision on designation and typography gives the names of a concept and their forms to Onomasia, so the contract and the checks of a glossary lie there.
- **A glossary defines no concept.** The meaning of a concept has one source, the unit that states it. A gloss of an entry restates that meaning for an audience, as the [theory of the glossary](../theory/glossary.md#^glossary) states.
- **The ideas of an exposition come from any activity.** A course or a piece of documentation has no concept records of `gnomon` behind its terms. Therefore, a glossary cannot require that every concept be recorded in `gnomon`.
- **A field refers to another field only by a logical target.** Under the decision on tool roles, a record of one field names a record of another field by a logical target typed by its contract.
- **A text has one glossary.** The decision on glossary entries binds one text to one glossary, so a binding needs one rule of precedence between an exposition and its project.

## Options weighed

| Option | Benefit | Reason it is not taken alone |
| ------ | ------- | ---------------------------- |
| An entry defines its concept in its own gloss | A glossary reads without its sources | Then, the meaning of a concept has two sources, against the decision on glossary entries |
| An entry references a concept record of `gnomon` only | One kind of target | A glossary of a course or of documentation requires research records for every concept |
| An entry references the unit of any source that states the concept, and may restate it for its audience | One source of meaning, for any exposition and any audience | Each source stating concepts must publish them, as linked units or as an export |
| The project alone binds its glossary | One binding per project | When the audience of an artifact needs another glossary, the artifact cannot change it |
| `ekthesis` owns glossaries and checks them on each exposition | The check of an exposition reads its glossary in one run | The decision on designation and typography gives glossaries to Onomasia, which owns the forms of a text, so `ekthesis` would keep a copy of a concern of Onomasia |

The first version of this decision took the third option for the reference, and bound a glossary by the exposition first and by its project otherwise. The amendment leaves the form of both to Onomasia, and keeps in `ekthesis` only the target by which an exposition names its glossary.

## Consequences

- The contract `onomasia:glossary` of Onomasia replaces the glossary schema of `geonexus`, and `ekthesis` publishes no glossary contract. The record of an exposition names its glossary by a logical target typed by `onomasia:glossary`, which Anagraphe resolves, and `ekthesis` checks no glossary.
- No contract of `ekthesis` carries a concept as a presented unit, since the research export is retired.
- The decision of `gnomon` on terminology left open whether a glossary entry is the lexical face of a concept record. The first version of this decision answered that each entry names the concept unit that it references, in any source; the answer now belongs to Onomasia.
- The scan of forbidden forms is a check of Onomasia. Onomasia reads the audiences of a text, with their ancestors and descendants, from the scope table that `ekthesis scope-table` derives from the audience records, under the [decision on audiences](audiences.md).
