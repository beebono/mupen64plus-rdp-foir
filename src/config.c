#include "config.h"

void foir_config_defaults(struct foir_config *c)
{
    memset(c, 0, sizeof(*c));
    c->fast_combiner = true;
    c->relaxed_precision = false;
    c->fast_persp = false;
    c->no_lod = false;
    c->frame_skip = 0;
    c->skip_min_prims = 100;
    c->interlace_hack = true;
    c->threads = 0;
    c->mt_helper = true;
    c->defer_drain = true;
    c->specialize = true;
    c->neon = true;
    c->early_z = true;
    c->fill_dedup = true;
    c->vsync = true;
    c->skip_dup = true;
    c->filter = false;
    c->widescreen = false;
    c->vi_aa = c->vi_dedither = false;
    c->vi_divot = c->vi_gamma = true;
    c->crop_h = false;
    c->crop_v = false;
}
