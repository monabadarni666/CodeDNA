import type { AIReview, AskResult, DependencyGraph, FullAnalysis, TestDrafts } from '../lib/types'

const repo = 'ai-review-demo'
const base = '9006f6e9c5749737032ee82ec906fb0245857d0d'
const target = 'b5c4f2731e403730c82097d47f2d03d820974724'

export const sampleGraph: DependencyGraph = {
  repository: repo, file_count: 3, node_count: 3, edge_count: 2,
  nodes: [
    { id: 'app/services/users.py::get_user', name: 'get_user', qualified_name: 'get_user', kind: 'function', file: 'app/services/users.py', line: 2, end_line: 4 },
    { id: 'app/auth.py::login', name: 'login', qualified_name: 'login', kind: 'function', file: 'app/auth.py', line: 5, end_line: 11 },
    { id: 'app/main.py::start', name: 'start', qualified_name: 'start', kind: 'function', file: 'app/main.py', line: 4, end_line: 9 },
  ],
  edges: [
    { source: 'app/auth.py::login', target: 'app/services/users.py::get_user', relationship: 'calls', confidence: 'candidate', call_lines: [7] },
    { source: 'app/main.py::start', target: 'app/auth.py::login', relationship: 'calls', confidence: 'candidate', call_lines: [6] },
  ], impact: null,
}
export const sampleAnalysis: FullAnalysis = {
  repository: repo, base_commit: base, target_commit: target,
  summary: { changed_file_count: 1, changed_python_file_count: 1, changed_symbol_count: 1, scored_count: 1, unknown_count: 0, highest_level: 'medium' },
  files: [{ old_path: 'app/services/users.py', new_path: 'app/services/users.py', change_type: 'modified' }],
  symbols: [{ old_path: 'app/services/users.py', new_path: 'app/services/users.py', qualified_name: 'get_user', kind: 'function', change_type: 'modified', graph_matched: true, score: 64, level: 'medium', direct_count: 1, indirect_count: 1, impacted_file_count: 2, direct_callers: ['app/auth.py::login'], indirect_callers: ['app/main.py::start'], reasons: ['Direct caller expects a removed dictionary key.', 'Change propagates into the login flow.'] }],
  methodology: 'Illustrative heuristic scoring — not a bug probability.', notes: ['Sample preview data. Connect a local or GitHub repository for a real analysis.'],
}
export const sampleReview: AIReview = {
  repository: repo, base_commit: base, target_commit: target, model: 'gpt-4.1-mini',
  summary: "get_user replaces the 'active' key with 'status', while login still reads 'active'. This may cause a KeyError and break authentication.",
  findings: [{ title: 'Return contract mismatch breaks login', severity: 'medium', explanation: 'login references user["active"] but get_user now returns a dictionary with "status" instead. This can raise KeyError.', evidence_ids: ['E001', 'E002', 'E003'], test_recommendation: 'Test login with the updated get_user output and assert that missing fields are handled safely.' }],
  overall_recommendation: 'Update callers or restore compatibility before deployment.', evidence_count: 4, warning: 'Illustrative AI hypothesis, not a verified defect.',
}
export const sampleTests: TestDrafts = {
  repository: repo, base_commit: base, target_commit: target, model: 'gpt-4.1-mini',
  summary: 'Suggested regression coverage for the changed user dictionary contract.',
  drafts: [{
    title: 'test_login_handles_missing_active_key',
    rationale: 'Check the impact on login when get_user no longer returns active.',
    evidence_ids: ['E001', 'E002'],
    pytest_code: 'import pytest\nfrom app.auth import login\n\ndef test_login_handles_missing_active_key():\n    # Draft: adapt to the real function signature.\n    with pytest.raises(KeyError):\n        login(42)\n',
    assumptions: 'Assumes login(42) calls the changed get_user and propagates KeyError; review and adapt before running.',
    syntax_valid: true,
  }], evidence_count: 4, warning: 'Draft code is not executed or semantically verified.',
}
export const sampleAnswer: AskResult = {
  repository: repo, base_commit: base, target_commit: target, model: 'gpt-4.1-mini',
  question: 'What might break after changing get_user?', status: 'supported',
  answer: 'The login flow may raise KeyError: get_user now returns status instead of active, but login still accesses user["active"]. Review the return contract and adapt callers before deployment.',
  citations: [{ evidence_id: 'E002', revision: 'target', commit: target, path: 'app/services/users.py', qualified_name: 'get_user', start_line: 2, end_line: 4, snippet: "return {'id': id, 'status': 'enabled'}", truncated: false }, { evidence_id: 'E003', revision: 'target', commit: target, path: 'app/auth.py', qualified_name: 'login', start_line: 5, end_line: 11, snippet: "if not user['active']:", truncated: false }],
  limitations: 'Only changed-code evidence and call graph context were inspected.', suggested_questions: ['What tests should I add?', 'Which callers rely on get_user?'], evidence_count: 4,
  warning: 'Sample answer, not a live AI request.',
}
