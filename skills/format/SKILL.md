---
name: translation-format
description: Review IDs and references which must survive bilingual operational translation.
---
# Identifiers (QA-IDENTIFIER)

Preserve exact reference identifiers, placeholders and substitutions unless the specification permits transformation. In "Use form TR-619 and enter {region}" identifiers TR-619 and {region} must survive translation intact as "使用TR-619表格并填写{region}". Changing TR-619 to TR-691 breaks the reference. Changing text outside placeholders is normally acceptable. Distinguish reference strings and human-readable labels; a harmless typography difference is not automatically a substantive defect.
