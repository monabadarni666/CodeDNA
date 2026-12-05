import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.routes import analysis as analysis_routes
from app.integrations import github_public as github
from app.main import app

client = TestClient(app)


def git(root: Path, *args: str) -> str:
    r = subprocess.run(['git','-C',str(root),*args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


@pytest.fixture
def setup(tmp_path, monkeypatch):
    workspace = tmp_path/'workspaces'
    workspace.mkdir()
    source = tmp_path/'source'
    source.mkdir()
    git(source,'init','-q')
    git(source,'config','user.name','CodeDNA Tester')
    git(source,'config','user.email','test@example.test')
    (source/'users.py').write_text('def get_user():\n    return 1\n')
    git(source,'add','.')
    git(source,'commit','-qm','initial')
    (source/'users.py').write_text('def get_user():\n    return 2\n')
    git(source,'add','.')
    git(source,'commit','-qm','changed')
    monkeypatch.setattr(analysis_routes,'WORKSPACES_DIR',workspace)
    monkeypatch.setattr(github,'_fetch_metadata',lambda ref: {'private':False,'size':100,'full_name':f'{ref.owner}/{ref.repo}'})
    def local_clone(ref,destination):
        subprocess.run(['git','clone','--quiet','--no-checkout',str(source),str(destination)],check=True)
        git(destination,'remote','set-url','origin',ref.git_url)
    monkeypatch.setattr(github,'_clone_repository',local_clone)
    return workspace,source


@pytest.mark.parametrize('url', [
    'https://evil.com/owner/repo',
    'http://github.com/owner/repo',
    'https://github.com:443/owner/repo',
    'https://user:password@github.com/owner/repo',
    'https://github.com/owner/repo?token=x',
    'https://github.com/owner/repo#fragment',
    'https://github.com/owner/repo/tree/main',
    'https://github.com/owner/../repo',
    'https://github.com/owner/repo%2Fchild',
    'https://github.com/owner/..',
    'file:///tmp/local',
    'git@github.com:owner/repo.git',
])
def test_rejects_unsafe_urls(url):
    with pytest.raises(github.GitHubImportError):
        github.parse_github_url(url)


def test_url_is_canonical():
    ref = github.parse_github_url('https://github.com/Octocat/Hello-World.git')
    assert ref.git_url == 'https://github.com/Octocat/Hello-World.git'
    assert ref.workspace_name.startswith('gh-octocat-hello-world-')


def test_import_and_commit_list(setup):
    resp = client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Server'})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data['reused'] is False
    assert len(data['commits']) == 2
    assert not (setup[0]/data['repository']/'users.py').exists()
    assert (setup[0]/data['repository']/'.git').is_dir()
    git_dir = setup[0]/data['repository']
    assert git(git_dir,'diff','--name-only',data['commits'][1]['sha'],data['commits'][0]['sha']) == 'users.py'
    history = client.get(f"/api/v1/github/repositories/{data['repository']}/commits")
    assert history.status_code == 200, history.text
    assert len(history.json()['commits']) == 2
    cached = client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Server'})
    assert cached.status_code == 200
    assert cached.json()['reused'] is True


def test_oversized_metadata(setup, monkeypatch):
    monkeypatch.setattr(github,'_fetch_metadata',lambda ref:{'private':False,'size':100_001,'full_name':f'{ref.owner}/{ref.repo}'})
    resp = client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Huge'})
    assert resp.status_code == 422
    assert not list(setup[0].iterdir())


def test_private_metadata(setup, monkeypatch):
    monkeypatch.setattr(github,'_fetch_metadata',lambda ref:{'private':True,'size':1,'full_name':f'{ref.owner}/{ref.repo}'})
    resp=client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Private'})
    assert resp.status_code == 403


def test_clone_error_cleans_tempdir(setup, monkeypatch):
    def broken(ref, dest):
        dest.mkdir()
        (dest/'file').write_text('leftover')
        raise github.GitHubImportError('clone failed',502)
    monkeypatch.setattr(github,'_clone_repository',broken)
    resp=client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Fail'})
    assert resp.status_code == 502
    assert not list(setup[0].iterdir())


def test_lock_prevents_parallel_import(setup):
    ref=github.parse_github_url('https://github.com/Example/Locked')
    (setup[0]/f'.{ref.workspace_name}.import.lock').write_text('held')
    resp=client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Locked'})
    assert resp.status_code == 409


def test_missing_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(analysis_routes,'WORKSPACES_DIR',tmp_path/'missing')
    resp=client.post('/api/v1/github/import',json={'repository_url':'https://github.com/Example/Repo'})
    assert resp.status_code == 503


def test_missing_import_list(setup):
    resp=client.get('/api/v1/github/repositories/gh-noexist-000000000000/commits')
    assert resp.status_code == 404


def test_cached_repository_rechecks_public_visibility(setup, monkeypatch):
    url = 'https://github.com/Example/Cached'
    created = client.post('/api/v1/github/import', json={'repository_url': url})
    assert created.status_code == 200
    monkeypatch.setattr(github, '_fetch_metadata', lambda ref: {
        'private': True, 'size': 100, 'full_name': f'{ref.owner}/{ref.repo}'
    })
    reused = client.post('/api/v1/github/import', json={'repository_url': url})
    assert reused.status_code == 403


def test_commit_list_rechecks_public_visibility(setup, monkeypatch):
    url = 'https://github.com/Example/Hidden'
    created = client.post('/api/v1/github/import', json={'repository_url': url})
    assert created.status_code == 200
    name = created.json()['repository']
    monkeypatch.setattr(github, '_fetch_metadata', lambda ref: {
        'private': True, 'size': 100, 'full_name': f'{ref.owner}/{ref.repo}'
    })
    history = client.get(f'/api/v1/github/repositories/{name}/commits')
    assert history.status_code == 403


def test_imported_repository_runs_full_analysis(setup):
    response = client.post(
        '/api/v1/github/import',
        json={'repository_url': 'https://github.com/Example/FullDemo'},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    commits = data['commits']
    analyzed = client.post(
        '/api/v1/repositories/full-analysis',
        json={
            'repository': data['repository'],
            'base_revision': commits[1]['sha'],
            'target_revision': commits[0]['sha'],
        },
    )
    assert analyzed.status_code == 200, analyzed.text
    result = analyzed.json()
    assert result['summary']['changed_file_count'] == 1
    assert result['summary']['changed_symbol_count'] == 1
    assert result['symbols'][0]['qualified_name'] == 'get_user'
