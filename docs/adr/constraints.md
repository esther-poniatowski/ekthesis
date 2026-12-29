---
tags:
  - decision
status: accepted
created: 2026-11-14
revised: 2026-12-29
index: "[Architecture decisions](docs/adr/_index.md)"
aliases:
  - Venue constraints
---
# Venue constraints

> [!WARNING] Amended
> On 2026-12-29, the researcher ruled that an exposition names its constraints in the records of the tool that defines them. `ekthesis` then defines only the constraints of a venue that no other tool owns. The sections below state the amended decision: the contract `ekthesis:exposition@4` names the constraints of an exposition by a list of logical targets, and its field declares no contract. The options weighed keep the options of the first decision, except the new version that the amendment takes, and add the options of the amendment.

> [!QUESTION] Goal: what does a constraints record hold, how does the record of an exposition name the constraints that bind it, and which tool checks each of their properties?

The constraints of a venue are the binding rules that the venue imposes on one kind of exposition, such as a submitted abstract or a printed poster. The [naming patterns of `geonexus`](https://github.com/esther-poniatowski/geonexus/blob/c878fe132de3f248703b16efed8a40e445ac980b/docs/rules/naming-patterns.md#venue-documents) define them as the rules extracted from the scope and the instructions of the venue, each with its source. `geonexus` writes them as Markdown notes, one table of constraints per note, beside the event or the artifact that they bind. The decision of `geonexus` on [tool roles](https://github.com/esther-poniatowski/geonexus/blob/6dfa05da353aacdf8c318a687a436a3c8204785b/docs/_decisions/tool-roles.md) assigns the constraints to `ekthesis`, at step 3 of its order of extraction. On 2026-11-14, the researcher decided that the constraints move to `ekthesis` now. Other tools also state constraints on an exposition: in a venue record of Obelos, each form field may state the limits of the venue on its answer.

## Decision

**Content.** A constraints record states the constraints of one venue on one kind of exposition. It follows the contract `ekthesis:constraints@1`, and holds:

- its identity, under `identity`: an id, by which the record of an exposition names it, and a title;
- its groups, under `groups`, each with an id, a label and an optional description, when the constraints fall into kinds;
- its sources, under `sources`, each with an id, a label and an optional location;
- its constraints, under `constraints`, in reading order;
- optional notes, under `notes`, in Markdown. ^constraints-content

A constraint holds an id, a label, the requirement as the venue states it, and the ids of the sources that state the requirement. It may name its group, and add a source note: the section of a source that states the requirement, or the part of the requirement that each source states. The notes hold the provenance of the record and the content that binds no exposition, such as the suggestions of a venue or the identification of its event. The record may also carry a block `metadata` reserved to its consumer, as an audience record does; `ekthesis` admits any content there and checks none. ^constraint

**Sources declared once.** A source is declared once, and each constraint cites it by id. A source is a document of the venue, such as its call for abstracts, or a person who relayed a rule. Its location is the address of a page, or the logical target of the record that transcribes the source, such as a note of instructions. A source read nowhere, such as a rule relayed by the author, has no location. ^sources

**Units.** Under [ADR 0006 of Anagraphe](https://github.com/esther-poniatowski/anagraphe/blob/main/docs/adr/0006-logical-targets.md), each group, each source and each constraint is a unit of the record, since its definition declares its identifier by `x-identifier`. The specification of an exposition therefore names the constraint that a decision meets by a logical target, such as `{id: constraints_submission_2026-11_pints, unit: poster-size}`, and names a group of constraints the same way. The units of one record share one namespace, so a group, a source and a constraint take distinct ids, and the check reports an id that two of them share. ^units

**Names of the constraints of an exposition.** Under `ekthesis:exposition@4`, the field `constraints` of the record of an exposition lists the records, or the units of records, that state the constraints binding it. Each entry is a logical target. A target names a whole record, such as a constraints record, or one unit of a record. For example, `{id: example-journal, unit: summary}` names one form field of an Obelos venue. The list holds at least one target, and no target written twice. The field declares no `x-target-contract`, so the record of any tool may state the constraints. Under [rule 1 of the references across fields](https://github.com/esther-poniatowski/geonexus/blob/71f5ae1cc8efa4d4b403f60522a46c804e65d938/docs/_decisions/tool-roles.md#references-across-fields), such a field also admits a Markdown note that declares an `id` in its frontmatter, such as a note of constraints of `geonexus`. The field admits no link. ^constraints-names

**Owner of a definition.** The tool that owns a venue or a framework of rules defines its constraints in its own records, and `ekthesis` copies none of them. The contract `ekthesis:constraints@1` defines the constraints of a venue that no other tool owns, such as the call for posters of a conference. When a tool comes to own such a venue, the records of that tool replace the constraints records of that venue. The field `constraints` names the records of that tool in the same way. ^constraints-owner

**Retained version.** Under the [versioning rule of `geonexus`](https://github.com/esther-poniatowski/geonexus/blob/71f5ae1cc8efa4d4b403f60522a46c804e65d938/docs/_decisions/tool-roles.md#shared-conventions), a published schema is never rewritten, so `ekthesis:exposition@3` keeps its field `venue-constraints` unchanged. That field names one record of `ekthesis:constraints`, of any version, by a target naming no unit, or names a note of constraints by a link. The entry of `x-target-contract` names no version, because no rule of `ekthesis` reads the fields of a constraints record: ADR 0006 of Anagraphe pins a version only for a field whose tool reads the target record. ^retained-venue-constraints

**Check.** `ekthesis check` validates a constraints record against its schema. A conforming record is then checked by the rules that read its identifiers through the annotations of its schema, as for an argument record:

- `unique-identifiers` reports a group, a source or a constraint whose id repeats an earlier item of its collection;
- `unique-units` reports a group, a source or a constraint whose id repeats an item of another collection, since a logical target naming that id would be ambiguous; the first item in the order groups, sources, constraints keeps the id. Anagraphe reports such a unit only through a target that names it, as `ambiguous-unit`, so the rule reports it where the record declares it.

Anagraphe checks the rest under its ADR 0006. The fields `group` and `sources` of a constraint declare by `x-units` the arrays `groups` and `sources` of the record, so Anagraphe reports a group or a source that the record does not declare as `unknown-unit-reference`. Anagraphe resolves each target of `constraints`, and reports a target that names no record as `unknown-record`. Under `ekthesis:exposition@3`, it resolves the target of `venue-constraints`, and reports a record of another contract as `target-contract-mismatch`. Anagraphe also reports two records of a repository holding one id, and a target naming an absent unit. ^constraints-check

## Constraints that decide the form

- **A venue states its rules once.** Every exposition for the venue must meet the same constraints, so the record names no project and no exposition.
- **A constraint carries its source.** A requirement whose source is unknown cannot be verified against the venue, and the sources of a venue age at different rates.
- **A specification answers each constraint.** The specification of an exposition records the decision that meets each constraint, so each constraint needs a stable name that survives the rewording of its label.
- **A record refers to a record of another tool only by a logical target.** Under rule 1 of the references across fields of the decision on tool roles, Anagraphe checks each logical target, and its contract when the field declares one. `ekthesis` resolves no target itself.
- **The owner of a venue states its constraints.** Obelos owns the venues of peer review, and each form field of its venue records may state the limits of its answer. A copy in `ekthesis` would differ from the record of its owner after each revision of that record.
- **An exposition meets constraints stated in several records.** The rules of a venue and the limits of several form fields can bind one exposition together.
- **A published schema is never rewritten.** Each change of a contract takes a new version, so a record of an earlier version stays valid.

## Options weighed

| Option | Benefit | Reason it is not taken |
| ------ | ------- | ---------------------- |
| Keep the constraints as Markdown notes of `geonexus` | No migration; each note keeps its free layout | No tool checks a note, an exposition names a note by a link that no contract types, and the decision on tool roles assigns the constraints to `ekthesis` |
| Defer the contract until a check of `ekthesis` reads the constraints | The fields are fixed by their first reader | The notes would keep growing in the vault meanwhile, and a specification could name no constraint by a target; a check that reads the record later adds rules without changing its form |
| A source written as text in each constraint, as in the unused schema of `geonexus` | One row reads alone, and the notes convert line by line | The same link repeats on every row of a note, and an abbreviation such as `call` holds its meaning only in the prose of the notes |
| Groups nesting their constraints | The reading order of the groups is the order of the file | A record without groups would need a second form, and moving a constraint between groups would move its text |
| Copy the constraints of another tool into a constraints record | One contract states every constraint of an exposition | The copy differs from the record of its owner after each revision of that record, and `ekthesis` would define the constraints of venues that it does not own |
| A target typed by the list of the contracts that state constraints | Anagraphe reports a target that names an unrelated record | The exposition contract would take a new version for each tool that comes to state constraints |
| One target, as in `ekthesis:exposition@3` | One form of the field | An exposition bound by several records could name only one of them |
| A link to a note of constraints kept in `ekthesis:exposition@4` | A note that declares no `id` is named as it stands | A note gains a logical target by declaring an `id` in its frontmatter, and a record that names a note by a link stays valid under `ekthesis:exposition@3` |
| `x-target-contract` pinned to `ekthesis:constraints@1`, in `ekthesis:exposition@3` | A new version of the constraints contract is reviewed before an exposition accepts it | Each new version of the constraints contract would force a new version of the exposition contract, although no rule of `ekthesis` reads the target |

The present decision moves the constraints now, declares the sources once, and names each group by a reference. The first version of this decision widened `venue-constraints` within `ekthesis:exposition@3`, before the versioning rule forbade the change of a published schema. The amendment keeps that version unchanged, and names the constraints of an exposition in `ekthesis:exposition@4` by a list of targets, in a field that declares no contract.

## Consequences

- The schema `ekthesis:constraints@1` replaces the Markdown notes of constraints in `geonexus`, with its skeleton `data/skeletons/constraints.yml`, and the unused constraints schema of `geonexus` is retired. The records stay in the content of the consumer, beside the event or the artifact that they bind.
- A source that is neither a page nor a record, such as a PDF without a transcription or a file of a project, has no location in the record. The consumer transcribes it into a record, or names it in the label of the source.
- When a consumer raises its pin of `ekthesis`, its regenerated registry of schemas holds `ekthesis:exposition@4`. The schemas of the earlier versions keep their bytes, since a parent registry requires identical bytes for one shared contract.
- A record that names a note of constraints by a link stays valid at `ekthesis:exposition@3`. The record migrates to `ekthesis:exposition@4` by listing its constraints under `constraints`, once the note declares an `id` or becomes a constraints record.
- Anagraphe no longer checks the contract of a target of `constraints` under `ekthesis:exposition@4`. A target naming an unrelated record passes the check, and only a reader of the exposition can detect it.
- No rule compares an exposition with its constraints yet: the record serves the author and the specification until such a check reads it.
