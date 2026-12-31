---
name: aueg-register-screen
description: Screen German temporary staffing suppliers against the Federal Employment Agency's public Arbeitnehmerüberlassung permit-holder list. Use for supplier onboarding, periodic re-screening, and individual or batch name/address verification, not binding legal status.
---

# AÜG Register Screen｜德国劳务派遣许可名录筛查

Use the official list at https://www.spitzenverbaende.arbeitsagentur.de/ and its public browser feed at https://www.spitzenverbaende.arbeitsagentur.de/json/gesamt.json. The latter is a website implementation detail, not a documented stable API. The list is updated daily according to the website and only the competent Agentur für Arbeit provides binding third-party status information.

## Workflow

1. Ask for the full contracting legal entity name (including legal form). Request street + house number, postal code, city and country if absent. Do not silently substitute a brand, parent, affiliate or branch for the legal entity. If the user only supplied a name, proceed as preliminary identity-unverified screening.
2. Prefer the standard MCP tool `screen_supplier` or `screen_suppliers` when available. Otherwise, when local execution is available, use `python3 scripts/screen.py --name "Legal entity" --street "Street 1" --postal-code "12345" --city "City" --country "Deutschland"` relative to this skill. For a batch, run `python3 scripts/screen.py --csv /path/to/suppliers.csv` (headers: name,street,postal_code,city,country). Download once per run; all matching is local. Do not upload supplier lists to third-party services or public repositories.
3. If neither execution nor MCP is available, use the official site's live full-text search (Volltextsuche, Gesamtliste) in a browser. Check visible complete results, alternate spelling and address, and capture the retrieval time and source link. If only a web-search result is available, report information as preliminary; a missing indexed result must never be treated as a definitive non-match. If live access fails, report source unavailable and direct user to manual verification.
4. Return the exact status, matched registry name/address if any, retrieval timestamp, official source, evidence limitations, and follow-up. Include HTTP Last-Modified, SHA-256, count when available. Never invent or infer a permit number, expiry, or scope (not in the feed). A source error, incomplete results, or questionable freshness is NOT a negative result.
5. For regular commercial Arbeitnehmerüberlassung requiring a permit, use a conservative recommendation: if identity, listing, or source status is unclear, hold new contract execution and worker deployment pending verification. Request a current Erlaubnisbescheid; confirm current validity with the competent Agentur für Arbeit if unresolved. For existing supply arrangements, escalate to qualified legal/compliance staff, do not automatically terminate. If confirmed no required valid permit, do not carry out the regulated activity. Account for statutory exemptions and genuine independent Werkvertrag/Dienstvertrag separately.

## Status interpretations

- listed_name_address_match: preliminary exact name and complete address match only; no legal or overall compliance approval.
- identity_unverified: name found but address incomplete or multiple matching records; verify identity.
- address_mismatch: name found but supplied address differs; investigate.
- possible_match: candidate only; similar names never count as confirmed.
- not_found: non-match in retrieved complete list; not proof of no licence or wrongdoing.
- source_freshness_unverified / source_unavailable: no reliable negative or positive status.
- Confirmed no permit: only following adequate authority/other legal evidence, outside automated screening output.

Read [legal context](references/legal-context.md) if asked about consequences, legal distinctions, or controls. The tool is read-only and advisory. Never use public results as proof of fraud, immigration status, social-insurance payment, or individual worker eligibility. Do not publish user-specific investigations; use fictional fixtures in public documentation.


## 中文操作要点

1. 使用签约法人的完整法定名称和实际地址，不能擅自替换为品牌、母公司、关联公司或分支。
2. 优先 MCP；否则运行脚本，再无法执行则使用官网实时检索。仅有搜索引擎索引时标明证据有限；官网访问失败不得输出未查到。
3. 单家及批量筛查只使用公开官网数据，在本地匹配，不对外上传企业清单。
4. 展示原始筛查状态、命中名称地址、查询时间、来源、证据局限和下一步。不得编造许可证编号、有效期或许可范围。
5. 名录命中仅为初步证据，名称相似或地址不全须核实；未命中不证明无许可证或违法；来源异常不构成肯定或否定结论。
6. 对依法须获许可而关键证据存疑的新增业务，建议暂缓签约执行及进场，核实当期许可证（Erlaubnisbescheid）、法人主体，必要时向主管就业局确认。对现有合同提请专业审核；真正独立外包及法定例外需单独分析。

参考：[中英双语法律背景](references/legal-context.md)。
