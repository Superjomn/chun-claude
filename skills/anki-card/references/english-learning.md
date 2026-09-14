# English-learning cards

Use this reference only for English vocabulary and phrase cards. The successful response
must follow the shared output contract in `SKILL.md` and one template below.

- Accept exactly one English word or phrase. If the input clearly requests multiple
  English cards, ask for one item and do not emit a partial card.
- Prefer the primary learner-relevant meaning when an item is ambiguous. Keep the card
  compact and do not add fields outside the selected template.

## Vocabulary

Use this mode when the input is a single English word.

- Use the canonical dictionary form as the heading term: normally lowercase, except for
  proper nouns or conventional capitalization.
- Cover one primary learner-relevant sense and one part of speech. Do not combine unrelated
  senses into one card.
- Give a short English definition and a concise Simplified Chinese meaning.
- Give standard IPA. Include UK and US variants only when their pronunciations meaningfully
  differ; label the variants briefly.
- Write exactly three natural English example sentences. Put an accurate Simplified Chinese
  translation on the next indented line under each sentence.
- Keep synonyms and antonyms aligned with the selected sense. Write `None` rather than
  forcing an inaccurate entry.
- Make the usage tip one short sentence focused on register, collocation, or a common
  distinction.

Use this exact field order and Org structure:

```org
** TODO <word> :anki:
- *Part of Speech:* <part of speech>
- *Definition:* <concise English definition>
- *Chinese Meaning:* <concise Simplified Chinese meaning>
- *Pronunciation:* <IPA>
- *Example Sentences:*
  1. <English sentence>
     <Chinese translation>
  2. <English sentence>
     <Chinese translation>
  3. <English sentence>
     <Chinese translation>
- *Synonyms:* <comma-separated synonyms or None>
- *Antonyms:* <comma-separated antonyms or None>
- *Usage Tips:* <one short sentence>
```

Example shape:

```org
** TODO directive :anki:
- *Part of Speech:* noun
- *Definition:* An official instruction or order given by someone in authority.
- *Chinese Meaning:* 指令；指示
- *Pronunciation:* /dəˈrek.tɪv/ (UK), /dɪˈrek.tɪv/ (US)
- *Example Sentences:*
  1. The manager issued a directive to reduce overtime work.
     经理下达了减少加班的指令。
  2. The government released a new directive on health regulations.
     政府发布了一项关于卫生法规的新指示。
  3. We must follow the directive from headquarters.
     我们必须遵循总部的指令。
- *Synonyms:* order, instruction, command, mandate
- *Antonyms:* None
- *Usage Tips:* Often used for formal instructions in business, military, or government contexts.
```

## Phrase

Use this mode when the input is one English phrase, idiom, collocation, or phrasal verb.

- Use the canonical phrase as the heading term, normally lowercase.
- Give a concise Simplified Chinese gloss and a one-sentence English explanation.
- Write exactly two natural English examples. Do not translate the example sentences.
- Bold the target phrase in each example with Org emphasis, such as `*low-hanging fruit*`.
- Keep the usage tip to one short sentence and list no more than three genuinely related
  phrases. Write `None` if no useful related phrase applies.

Use this exact field order and Org structure:

```org
** TODO <phrase> :anki:english:
- *Chinese Meaning:* <concise Simplified Chinese gloss>
- *Meaning:* <concise English explanation>
- *Examples:*
  1. <English sentence containing *the phrase*>
  2. <English sentence containing *the phrase*>
- *Usage Tips:* <one short sentence>
- *Related Phrases:* <up to three comma-separated phrases or None>
```

Example shape:

```org
** TODO low-hanging fruit :anki:english:
- *Chinese Meaning:* 容易实现的目标；容易解决的问题
- *Meaning:* A task or opportunity that can be handled quickly with relatively little effort.
- *Examples:*
  1. Cutting out sugary drinks was the *low-hanging fruit* in her new diet.
  2. The update fixed the *low-hanging fruit* before tackling deeper architectural issues.
- *Usage Tips:* Commonly used in business and technical contexts for easy early wins.
- *Related Phrases:* quick win, easy target, first step
```

## Org-only payload check

Before responding, check the generated payload itself:

- The first line begins with `** TODO` and ends with the required Org tags.
- Field labels use Org bold form `*Label:*`, never Markdown form `**Label:**`.
- Nested ordered lists and continuation lines are indented as shown in the templates.
- The payload contains no Markdown heading marker, Markdown link, inline backtick, or code
  fence.
