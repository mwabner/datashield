export const ACTIONS: Record<string, string> = { drop: 'Entfernen', keep: 'Beibehalten', mask: 'Maskieren', token: 'Pseudonymisieren', bucket: 'Gruppieren', prefix: 'Generalisieren', year: 'Jahr extrahieren', replace: 'Ersetzen', redact: 'Bereinigen' }
export const CLASSES: Record<string, string> = { sensitive: 'Sensibel', identifier: 'Identifikator', quasi: 'Indirekter Identifikator', numeric: 'Numerisch', unknown: 'Unbekannt' }
export const KI_BLOCKED = ['token', 'replace', 'redact']
export const FORMATS = ['csv', 'tsv', 'xlsx', 'json', 'jsonl', 'parquet']
export const DELIMITERS: [string, string][] = [[';', 'Semikolon'], [',', 'Komma'], ['|', 'Senkrechtstrich'], ['\t', 'Tabulator']]
export const STEPS = ['Import', 'Analyse', 'Feldregeln', 'Vorschau', 'Prüfung', 'Export']
