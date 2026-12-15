"""Dispatcher for authored original shorts; visual/final approval stays explicit."""
from . import piston_story


def build(video_id,t,ctx):
    if video_id!=7:
        raise NotImplementedError(f'Original video{video_id:02d} has a preserved script but no accepted scene build yet')
    if ctx.get('diagnostic')=='contact_v1':
        from . import contact_proof07
        return contact_proof07.build(video_id,t,ctx)
    return piston_story.build(t,ctx)
