"""Loaded into the isolated desktop adapter with workspace.py. Never export raw CLI output."""
import datetime
import urllib.parse

PROVIDER_PATTERN = r'[a-z0-9][a-z0-9_.-]{0,79}'
MODEL_PATTERN = r'[a-z0-9][a-z0-9_.-]{0,79}/[A-Za-z0-9_.:/+-]{1,200}'


def provider_id(value):
    return isinstance(value, str) and re.fullmatch(PROVIDER_PATTERN, value)


def provider_rows(value):
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def provider_json(*args, timeout=60):
    raw = oc(*args, '--json', optional=True, seconds=timeout)
    try:
        data = json.loads(raw or 'null')
        return data if isinstance(data, dict) else {}
    except (TypeError, ValueError):
        return {}


def provider_time():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def provider_methods():
    # Only offer interactive flows actually exposed by this local Control UI.
    if not own_unit(GATE):
        return {}
    data = provider_json('gateway', 'call', 'models.authStatus',
                         '--expect-url', 'ws://127.0.0.1:18789',
                         '--params', '{"agentId":"main"}', '--timeout', '30000', timeout=50)
    if data.get('unavailable') or not isinstance(data.get('providerCapabilities'), list):
        return {}
    return data


def provider_status(row):
    for field in ('disabledReason', 'cooldownReason', 'blockedReason', 'reason', 'reasonCode', 'status'):
        value = row.get(field)
        if value in ('ok', 'expired', 'expiring', 'static', 'missing', 'rate_limit',
                     'billing', 'auth', 'unavailable', 'timeout', 'disabled', 'cooldown'):
            return value
        if value in ('auth_permanent', 'invalid_api_key', 'revoked'):
            return 'auth'
        if value in ('overloaded', 'service_unavailable', 'network'):
            return 'unavailable'
    return 'unknown'


def provider_summary():
    status = provider_json('models', 'status', '--agent', 'main')
    auth = status.get('auth')
    if not isinstance(auth, dict) or not isinstance(auth.get('providers'), list):
        raise Stop('provider_status')
    catalog = provider_json('models', 'list', '--all', '--agent', 'main')
    gateway = provider_methods()
    providers = {}

    def entry(name):
        if provider_id(name):
            return providers.setdefault(name, dict(provider=name, status='missing',
                accounts=[], methods=[], configured=False))

    for name in ('openai', 'anthropic', 'google', 'moonshot', 'minimax'):
        entry(name)
    for row in provider_rows(gateway.get('providerCapabilities')):
        dest = entry(row.get('provider'))
        if not dest:
            continue
        kinds = {x.get('kind') for x in provider_rows(row.get('loginOptions'))
                 if x.get('kind') in ('oauth', 'device-code', 'secret')}
        if row.get('quickApiKeySetup') is True:
            kinds.add('api-key')
        dest['methods'] = sorted(kinds)

    oauth = auth.get('oauth')
    if not isinstance(oauth, dict):
        oauth = {}
    # Profile IDs and plan metadata are only used inside this process.
    profiles = {}
    for row in provider_rows(oauth.get('providers')) + provider_rows(gateway.get('providers')):
        dest = entry(row.get('provider'))
        if not dest:
            continue
        dest['status'] = provider_status(row)
        native = row.get('nativeAuth')
        if native:
            dest['configured'] = True
            if dest['provider']=='claude-cli' and isinstance(native,dict):
                billing=native.get('kind')
                dest['accounts'].append(dict(kind='native', status=dest['status'],
                    billing=billing if billing in ('subscription','api') else 'unknown',
                    plan=native.get('plan') if native.get('plan') in ('Pro','Max','Team','Enterprise') else None))
        for item in provider_rows(row.get('profiles')):
            ident = item.get('profileId')
            if isinstance(ident, str):
                profiles[(dest['provider'], ident)] = item
    for item in provider_rows(oauth.get('profiles')):
        name, ident = item.get('provider'), item.get('profileId')
        if entry(name) and isinstance(ident, str):
            profiles.setdefault((name, ident), item)
    for row in provider_rows(auth.get('unusableProfiles')):
        name, ident = row.get('provider'), row.get('profileId')
        if entry(name) and isinstance(ident, str):
            key = (name, ident)
            profiles[key] = dict(profiles.get(key, {}), **row, status=row.get('kind'))
    for (name, _), item in profiles.items():
        dest = entry(name)
        kind = item.get('type')
        if kind not in ('api_key', 'oauth', 'token'):
            kind = 'unknown'
        billing = 'api' if kind == 'api_key' else 'unknown'
        if kind == 'oauth' and item.get('planLabel') in ('Plus', 'Pro', 'Team', 'Business', 'Enterprise', 'Edu', 'Google AI Ultra plan'):
            billing = 'subscription'
        dest['accounts'].append(dict(kind=kind, status=provider_status(item), billing=billing,
                                     plan=item['planLabel'] if billing=='subscription' else None))
        dest['configured'] = True
    for row in provider_rows(auth['providers']):
        dest = entry(row.get('provider'))
        if not dest:
            continue
        effective = row.get('effective')
        source = effective.get('kind') if isinstance(effective, dict) else None
        counts = row.get('profiles')
        if isinstance(counts, dict) and not dest['accounts']:
            for field, kind in [('apiKey', 'api_key'), ('oauth', 'oauth'), ('token', 'token')]:
                count = counts.get(field)
                if type(count) is int and 0 < count <= 100:
                    dest['accounts'].extend(dict(kind=kind, status=dest['status'] if kind=='oauth' else 'static',
                        billing='api' if kind=='api_key' else 'unknown') for _ in range(count))
        if source in ('env', 'models.json', 'config', 'profile', 'profiles', 'auth-profiles'):
            dest['configured'] = True
            if source in ('env', 'models.json', 'config') or not dest['accounts']:
                env = row.get('env')
                key = (source == 'env' and isinstance(env, dict)
                       and str(env.get('source', '')).endswith('_API_KEY'))
                dest['accounts'].append(dict(kind='api_key' if key else 'unknown', status='static',
                    billing='api' if key else 'unknown'))
    for dest in providers.values():
        states = [p['status'] for p in dest['accounts']]
        if not states and dest['status'] in ('ok', 'expired', 'expiring', 'static'):
            dest['accounts'].append(dict(kind='unknown', billing='unknown', status=dest['status']))
        if states or dest['status'] in ('ok', 'static', 'expired', 'expiring'):
            dest['configured'] = True
        if states and len(set(states)) == 1 and states[0] not in ('unknown', 'static'):
            dest['status'] = states[0]
        if dest['configured'] and dest['status'] in ('missing', 'static', 'unknown') and 'unknown' not in states:
            dest['status'] = 'configured'
    models = []
    for row in provider_rows(catalog.get('models')):
        key = row.get('key')
        if isinstance(key, str) and re.fullmatch(MODEL_PATTERN, key):
            entry(key.split('/')[0])
            models.append(dict(key=key, available=row.get('available') is True))
    return dict(providers=list(providers.values()), models=models, checked=provider_time(),
                catalogReady=isinstance(catalog.get('models'), list), gatewayReady=bool(gateway))


def provider_connect(name):
    # Re-check capabilities even if the panel has been left open.
    caps = provider_methods()
    if not caps:
        raise Stop('workspace_gateway')
    if not any(r.get('provider') == name and (r.get('quickApiKeySetup') is True or
            any(x.get('kind') in ('oauth', 'device-code', 'secret')
                for x in provider_rows(r.get('loginOptions'))))
            for r in provider_rows(caps.get('providerCapabilities'))):
        raise Stop('provider_method')
    data = provider_json('dashboard', '--browser-only')
    try:
        url = urllib.parse.urlsplit(data['browserUrl'])
        fragment = urllib.parse.parse_qs(url.fragment, strict_parsing=True)
        if (url.scheme != 'http' or url.netloc != '127.0.0.1:18789' or url.path not in ('', '/')
                or url.query or data.get('tokenIncluded') is not False
                or fragment.get('gatewayUrl') not in (['ws://127.0.0.1:18789'], ['ws://127.0.0.1:18789/'])
                or len(fragment.get('bootstrapToken', [])) != 1
                or 'token' in fragment or 'password' in fragment):
            raise ValueError()
    except (TypeError, AttributeError, ValueError, KeyError):
        raise Stop('provider_browser')
    target = url._replace(path='/settings/model-providers',
                          query=urllib.parse.urlencode(dict(connect=1, provider=name))).geturl()
    # Pass the short-lived browser handoff by pipe, outside webview state and CLI arguments.
    helper = ('import sys\nfrom gi.repository import Gio\n'
              'sys.exit(0 if Gio.AppInfo.launch_default_for_uri(sys.stdin.read(), None) else 1)')
    if run('/usr/bin/python3', '-I', '-c', helper, data=target, seconds=20, optional=True) is None:
        raise Stop('provider_browser')
    return True


def provider_probe(name):
    # This route is only invoked by the explicit confirmation in the dialog.
    report = provider_json('models', 'status', '--agent', 'main', '--probe',
                           '--probe-provider', name, '--probe-concurrency', '1',
                           '--probe-timeout', '15000', '--probe-max-tokens', '16', timeout=120)
    auth = report.get('auth')
    probes = auth.get('probes') if isinstance(auth, dict) else None
    if not isinstance(probes, dict) or not isinstance(probes.get('results'), list):
        raise Stop('provider_probe')
    results = []
    for row in provider_rows(probes['results']):
        if row.get('provider') != name:
            continue
        key = row.get('model')
        if not isinstance(key, str) or not re.fullmatch(MODEL_PATTERN, key) or not key.startswith(name+'/'):
            key = None
        state = row.get('status')
        if state not in ('ok', 'no_model', 'format', 'timeout', 'auth', 'rate_limit', 'billing', 'unavailable'):
            state = 'unknown'
        # Some OpenClaw builds group upstream 503 errors with 429. Prefer
        # an explicit HTTP status, without forwarding error text to the UI.
        if state != 'ok' and isinstance(row.get('error'), str):
            http = re.match(r'^(?:HTTP\s+)?(401|429|5\d\d)\b', row['error'])
            if http:
                state = {'401':'auth', '429':'rate_limit'}.get(http[1], 'unavailable')
        if state == 'ok' and not key:
            state = 'unknown'
        results.append(dict(model=key, status=state))
    return dict(checked=provider_time(), results=results)


def provider_action(action):
    if action == 'providers':
        return provider_summary()
    op, _, name = action.partition(':')
    if not provider_id(name):
        raise Stop('selection')
    if op == 'provider-login':
        return provider_connect(name)
    if op == 'provider-probe':
        return provider_probe(name)
    raise Stop('selection')
