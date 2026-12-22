// GENERATED FROM n8n/workflows/templates/kampagnen-import.template.ts – do not edit
// src/kampagnen-import.ts by hand. Regenerate: python n8n/workflows/scripts/gen_lead_quellen.py
// (embeds lib/kampagnen-import-core.js, docs/kampagnen/kampagne.schema.json and the select values
// of Lead-Regeln.Quellen, Leitfäden.Einsatz and Aktionen.Kanal-Art from airtable/schema.json, and the
// id of the attachment field Kampagnen.Aufnahme-Datei, empty while schema.json does not have it).
// Test agent/tests/test_n8n_kampagnen_import.py checks it is up to date.
//
// "StepSales – Kampagnen-Import" (#245, ADR-0028). Source only: not in n8n, never run.
// Contract: docs/contracts/kampagnen-import.md
// Default "nur prüfen": checks the intake file and shows what would be created; writes nothing.
// Writes only with nur_pruefen = false: Kampagne (Status Entwurf), Leitfäden (Status Entwurf),
// the intake file as attachment, one Lead-Regel and Aktionen (Aktiv = false, Scraping aktiv = false),
// links, one line in Fehler-Log. Without the attachment field it refuses to write.
// Activates nothing, overwrites nothing, deletes nothing.
import { workflow, node, trigger, ifElse, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_KAMPAGNEN = { __rl: true, mode: 'id', value: 'tbl0U04ayfsMry4mc', cachedResultName: 'Kampagnen' };
const T_LEITFAEDEN = { __rl: true, mode: 'id', value: 'tbl7dLbcDiAVM7ync', cachedResultName: 'Leitfäden' };
const T_REGELN = { __rl: true, mode: 'id', value: 'tbl9o4exgU3Wq1DoX', cachedResultName: 'Lead-Regeln' };
const T_AKTIONEN = { __rl: true, mode: 'id', value: 'tbltwhCG15ttfQ8aY', cachedResultName: 'Aktionen' };
const T_FEHLERLOG = { __rl: true, mode: 'id', value: 'tbl4Bi56YZstrhe6i', cachedResultName: 'Fehler-Log' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };
const AUTO = { mappingMode: 'autoMapInputData', value: {} };
const ID_MATCH = { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] };
const COND = { caseSensitive: true, leftValue: '', typeValidation: 'strict' };

const PRE = `__KILIB__
`;

const importCall = trigger({
  type: 'n8n-nodes-base.webhook',
  version: 2.2,
  config: {
    name: 'Import-Aufruf',
    parameters: {
      httpMethod: 'POST',
      path: 'stepsales-kampagnen-import',
      authentication: 'headerAuth',
      responseMode: 'responseNode',
      options: {}
    },
    credentials: { httpHeaderAuth: newCredential('StepSales Kampagnen-Import Secret') }
  },
  output: [{ json: { headers: {}, body: { nur_pruefen: true, datei_name: 'TEST-kampagne.json', datei: { format_version: '0.1' } } } }]
});

const validate = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Anfrage prüfen',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Schema of the intake file, embedded from docs/kampagnen/kampagne.schema.json by the generator.
const SCHEMA = __KAMPAGNE_SCHEMA__;
// Select values Airtable knows, embedded from airtable/schema.json by the generator.
const CHOICES = __KI_CHOICES__;
const j = $input.first().json || {};
const stamp = DateTime.now().setZone('Europe/Berlin').toFormat('yyyyLLdd-HHmmss');
return [{ json: kiRequest(j.body, SCHEMA, CHOICES, stamp) }];`
    }
  },
  output: [{ json: { valid: true, nur_pruefen: true, wahl: 'nichts', wer: '', datei_name: 'TEST-kampagne.json', testdaten: false, kampagnen_id: 'TEST_IMPORT_1', lauf: 'ki-20261210-140000', plan: { kampagnen_id: 'TEST_IMPORT_1', format_version: '0.1', kampagne: {}, leitfaeden: [], lead_regel: {}, aktionen: [], nicht_uebernommen: [] } } }]
});

const isValid = ifElse({
  version: 2.2,
  config: {
    name: 'Anfrage gültig?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.valid }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const respondBad = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort 400',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: 400 } }
  }
});

const fingerprint = node({
  type: 'n8n-nodes-base.crypto',
  version: 2,
  config: {
    name: 'Datei-Fingerabdruck',
    parameters: { action: 'hash', type: 'SHA256', value: expr("{{ JSON.stringify($('Import-Aufruf').first().json.body.datei, null, 2) }}"), dataPropertyName: 'datei_sha256', encoding: 'hex' }
  },
  output: [{ json: { datei_sha256: '0000000000000000000000000000000000000000000000000000000000000000' } }]
});

const findCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne suchen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, returnAll: false, limit: 10, filterByFormula: expr("UPPER(TRIM({Kampagnen-ID}))='{{ String($('Anfrage prüfen').first().json.kampagnen_id || '').replace(/[^A-Z0-9_]/g, '') || '-' }}'"), options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } }]
});

const findGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Leitfäden lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, returnAll: true, options: { fields: ['Leitfaden', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITTEST00001', Leitfaden: 'TEST Leitfaden', Kampagne: ['recKAMPTEST00001'] } }]
});

const findRules = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regeln lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, returnAll: true, options: { fields: ['Regel', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', Regel: 'TEST_IMPORT_1 – Lead-Regel', Kampagne: ['recKAMPTEST00001'] } }]
});

const findActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Aktionen lesen',
    executeOnce: true,
    alwaysOutputData: true,
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, returnAll: true, options: { fields: ['Aktion', 'Kampagne'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', Aktion: 'TEST Aktion', Kampagne: ['recKAMPTEST00001'] } }]
});

const decide = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Entscheiden',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `// Id of Kampagnen.Aufnahme-Datei from airtable/schema.json, embedded by the generator. Empty = not created yet.
const DATEI_FELD = __KI_DATEI_FELD__;
const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const rows = (name) => $(name).all().map((i) => flat(i.json || {})).filter((r) => r.id);
const req = $('Anfrage prüfen').first().json;
const existing = {
  kampagnen: rows('Kampagne suchen'),
  leitfaeden: rows('Leitfäden lesen'),
  lead_regeln: rows('Lead-Regeln lesen'),
  aktionen: rows('Aktionen lesen'),
};
const sha = ($('Datei-Fingerabdruck').first().json || {}).datei_sha256;
return [{ json: kiDecide(req, existing, { sha256: sha, now_iso: DateTime.now().toUTC().toISO(), datei_feld: DATEI_FELD }) }];`
    }
  },
  output: [{ json: { schreiben: false, status: 200, fall: 'neu', kampagnen_id: 'TEST_IMPORT_1', response: { ok: true, data: { modus: 'nur_pruefen', fall: 'neu' } } } }]
});

const shouldWrite = ifElse({
  version: 2.2,
  config: {
    name: 'Schreiben?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json.schreiben === true }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const respond = node({
  type: 'n8n-nodes-base.respondToWebhook',
  version: 1.5,
  config: {
    name: 'Antwort',
    parameters: { respondWith: 'json', responseBody: expr('{{ $json.response }}'), options: { responseCode: expr('{{ $json.status }}') } }
  }
});

const campaignRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Kampagne vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiCampaignRow($('Entscheiden').first().json).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { _op: 'create', Kampagne: 'TEST Kampagne', 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } }]
});

const isNew = ifElse({
  version: 2.2,
  config: {
    name: 'Neue Kampagne?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._op }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'create' }], combinator: 'and' }
    }
  }
});

const isFill = ifElse({
  version: 2.2,
  config: {
    name: 'Leere Felder füllen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ $json._op }}'), operator: { type: 'string', operation: 'equals' }, rightValue: 'update' }], combinator: 'and' }
    }
  }
});

const createCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: AUTO, options: { ignoreFields: '_op' } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } } }]
});

const fillCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne ergänzen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: ID_MATCH, options: { ignoreFields: '_op' } },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { 'Kampagnen-ID': 'TEST_IMPORT_1', Status: 'Entwurf' } } }]
});

const fileRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Datei vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiFileRow($('Entscheiden').first().json, kiOutputs($), $('Import-Aufruf').first().json.body.datei).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { record_id: 'recKAMPTEST00001', field_id: 'fldDATEITEST00001', filename: 'TEST_IMPORT_1-0000000000000000.json', file: 'e30=' } }]
});

const needFile = ifElse({
  version: 2.2,
  config: {
    name: 'Datei anzuhängen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.record_id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const uploadFile = node({
  type: 'n8n-nodes-base.httpRequest',
  version: 4.5,
  config: {
    name: 'Aufnahme-Datei anhängen',
    onError: 'continueRegularOutput',
    parameters: {
      method: 'POST', url: expr('https://content.airtable.com/v0/appLXW1HK6fe213yO/{{ $json.record_id }}/{{ $json.field_id }}/uploadAttachment'), authentication: 'predefinedCredentialType', nodeCredentialType: 'airtableTokenApi',
      sendBody: true, contentType: 'json', specifyBody: 'json', jsonBody: expr("{{ JSON.stringify({ contentType: 'application/json', filename: $json.filename, file: $json.file }) }}"),
      options: { timeout: 60000 }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: {} } }]
});

const guideRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Leitfäden vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'leitfaeden').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Leitfaden: 'TEST Leitfaden', Einsatz: 'standard', Status: 'Entwurf', Kampagne: ['recKAMPTEST00001'] } }]
});

const needGuides = ifElse({
  version: 2.2,
  config: {
    name: 'Leitfäden anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Leitfaden'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createGuides = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Leitfäden anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_LEITFAEDEN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recLEITTEST00001', fields: { Leitfaden: 'TEST Leitfaden', Status: 'Entwurf' } } }]
});

const ruleRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Lead-Regel vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'lead_regel').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Regel: 'TEST_IMPORT_1 – Lead-Regel', Aktiv: false, 'Scraping aktiv': false, Kampagne: ['recKAMPTEST00001'] } }]
});

const needRule = ifElse({
  version: 2.2,
  config: {
    name: 'Lead-Regel anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Regel'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createRule = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Lead-Regel anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_REGELN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recREGELTEST0001', fields: { Regel: 'TEST_IMPORT_1 – Lead-Regel' } } }]
});

const actionRows = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Aktionen vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiChildRows($('Entscheiden').first().json, kiOutputs($), 'aktionen').map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { Aktion: 'TEST Aktion', Aktiv: false, Kampagne: ['recKAMPTEST00001'] } }]
});

const needActions = ifElse({
  version: 2.2,
  config: {
    name: 'Aktionen anzulegen?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr("{{ !!$json['Aktion'] }}"), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const createActions = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Aktionen anlegen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_AKTIONEN, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recAKTTEST000001', fields: { Aktion: 'TEST Aktion', Aktiv: false } } }]
});

const finishRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Abschluss vorbereiten',
    alwaysOutputData: true,
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return kiFinishRow($('Entscheiden').first().json, kiOutputs($)).map((row) => ({ json: row }));`
    }
  },
  output: [{ json: { id: 'recKAMPTEST00001', Notiz: 'Import abgeschlossen: Lauf ki-20261210-140000' } }]
});

const needFinish = ifElse({
  version: 2.2,
  config: {
    name: 'Abschluss zu schreiben?',
    parameters: {
      conditions: { options: COND, conditions: [{ leftValue: expr('{{ !!$json.id }}'), operator: { type: 'boolean', operation: 'true', singleValue: true } }], combinator: 'and' }
    }
  }
});

const finishCampaign = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Kampagne abschließen',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_KAMPAGNEN, columns: ID_MATCH, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recKAMPTEST00001', fields: { Notiz: 'Import abgeschlossen: Lauf ki-20261210-140000' } } }]
});

const logRow = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Protokoll vorbereiten',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `const executionId = typeof $execution !== 'undefined' && $execution ? String($execution.id || '') : '';
return [{ json: kiLogRow($('Entscheiden').first().json, kiOutputs($), { now_iso: DateTime.now().toUTC().toISO(), execution_id: executionId }) }];`
    }
  },
  output: [{ json: { Kurztext: 'Kampagnen-Import: TEST_IMPORT_1 angelegt (Entwurf)', Stufe: 'info', Quelle: 'n8n', Workflow: 'StepSales – Kampagnen-Import', Meldung: '{}', Erledigt: true, Testdaten: true } }]
});

const writeLog = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Import protokollieren',
    onError: 'continueRegularOutput',
    parameters: { resource: 'record', operation: 'create', authentication: 'airtableTokenApi', base: BASE, table: T_FEHLERLOG, columns: AUTO, options: {} },
    credentials: AT
  },
  output: [{ json: { id: 'recLOGTEST000001' } }]
});

const result = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Ergebnis',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: PRE + `return [{ json: kiResult($('Entscheiden').first().json, kiOutputs($)) }];`
    }
  },
  output: [{ json: { status: 200, response: { ok: true, data: { modus: 'schreiben', fall: 'neu', kampagnen_id: 'TEST_IMPORT_1' } } } }]
});

const note = sticky('## StepSales – Kampagnen-Import\nVertrag: docs/contracts/kampagnen-import.md (#245, ADR-0028).\n- Auth: Header-Auth mit eigenem Secret (Credential „StepSales Kampagnen-Import Secret“), nicht das Secret der Agents.\n- Vorgabe „nur prüfen“: Ohne nur_pruefen = false wird nichts geschrieben; die Antwort zeigt, was angelegt würde.\n- Geschrieben wird immer unwirksam: Kampagne und Leitfaden „Entwurf“, Aktion und Lead-Regel nicht aktiv, Scraping aus. Rechtsgrundlage und Leitfaden-Version setzt der Import nie.\n- Schreiben dürfen Denis und Adel (ausgeloest_von). Die Datei hängt danach an der Kampagne (Aufnahme-Datei); fehlt das Feld in Airtable, wird nichts geschrieben.\n- Gibt es die Kampagnen-ID schon: ohne bei_vorhandener_kampagne = fehlendes_ergaenzen wird nichts geschrieben. Eine Kampagne, die nicht mehr „Entwurf“ ist, wird nie geändert.\n- Der Import überschreibt nichts und löscht nichts. Bricht ein Schritt ab, bleibt an der Kampagne die Notiz „Import unvollständig“ und im Fehler-Log steht ein Eintrag der Stufe error.\n- Kein Error-Workflow „Fehler-Stopp“ anhängen: er würde das Wählen abschalten.', { color: 4 });

export default workflow('stepsales-kampagnen-import', 'StepSales – Kampagnen-Import')
  .add(importCall)
  .to(validate)
  .to(isValid
    .onTrue(fingerprint.to(findCampaign.to(findGuides.to(findRules.to(findActions.to(decide.to(shouldWrite
      .onTrue(campaignRow.to(isNew
        .onTrue(createCampaign)
        .onFalse(isFill
          .onTrue(fillCampaign)
          .onFalse(fileRow))))
      .onFalse(respond))))))))
    .onFalse(respondBad))
  .add(createCampaign)
  .to(fileRow)
  .add(fillCampaign)
  .to(fileRow)
  .add(fileRow)
  .to(needFile.onTrue(uploadFile).onFalse(guideRows))
  .add(uploadFile)
  .to(guideRows)
  .add(guideRows)
  .to(needGuides.onTrue(createGuides).onFalse(ruleRows))
  .add(createGuides)
  .to(ruleRows)
  .add(ruleRows)
  .to(needRule.onTrue(createRule).onFalse(actionRows))
  .add(createRule)
  .to(actionRows)
  .add(actionRows)
  .to(needActions.onTrue(createActions).onFalse(finishRow))
  .add(createActions)
  .to(finishRow)
  .add(finishRow)
  .to(needFinish.onTrue(finishCampaign).onFalse(logRow))
  .add(finishCampaign)
  .to(logRow)
  .add(logRow)
  .to(writeLog)
  .to(result)
  .to(respond)
  .add(note)
  .group('Prüfen und entscheiden', [fingerprint, findCampaign, findGuides, findRules, findActions, decide, shouldWrite], { description: 'Fingerabdruck der Datei, Bestand in Airtable lesen, entscheiden: nur zeigen, ablehnen oder schreiben.' })
  .group('Protokoll und Antwort', [logRow, writeLog, result], { description: 'Eine Zeile im Fehler-Log (wer, wann, welche Datei, was geschrieben wurde), dann die Antwort.' });
