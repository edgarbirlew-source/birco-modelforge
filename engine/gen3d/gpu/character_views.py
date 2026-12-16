import hashlib
import os


def approved_views(job, directory):
    """Validate and return the exact approved cardinal JPEGs. Never transcode."""
    plan = job['character_plan']
    order = ['front', 'left', 'right', 'back']
    views = plan.get('views')
    if (plan.get('version') != 2 or plan.get('recipe') != 'multi_character' or
            plan.get('reviewers') != ['Claude', 'Gemini', 'OpenAI'] or
            job.get('model') != 'hunyuan3d_2mv' or not isinstance(views, list) or not 2 <= len(views) <= 4):
        raise RuntimeError('Invalid multi-character worker plan')
    names, role_files, digests, contents, ranks = [], {}, {}, {}, []
    for n, view in enumerate(views):
        role = view.get('view')
        if role not in order or view.get('n') != n:
            raise RuntimeError('Invalid cardinal role or index')
        name = 'photo_%d.jpg' % n
        with open(os.path.join(directory, name), 'rb') as photo:
            data = photo.read()
        digest = hashlib.sha256(data).hexdigest()
        if digest != view.get('sha256') or digest in digests.values() or not data.startswith(b'\xff\xd8'):
            raise RuntimeError('Character view differs from approved JPEG')
        names.append(name)
        ranks.append(order.index(role))
        role_files[role], digests[role], contents[name] = name, digest, data
    digest = hashlib.sha256('\n'.join(role + ':' + d for role,d in digests.items()).encode()).hexdigest()
    if (ranks[0] != 0 or ranks != sorted(set(ranks)) or names != job.get('images') or
            role_files != job.get('views') or digest != plan.get('sha256')):
        raise RuntimeError('Character view manifest mismatch')
    return contents, digests, digest
