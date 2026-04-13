"""Object-creation modules for the Meridian dataset generator.

Each sub-module exposes a single `generate(store, sid_mgr, faker) -> None`
function that populates the store with one SharpHound object type. See
generator-specs/02-module-object-generators.md § Common Shape.

The Phase 1 ("structural") modules are the ones imported below. The Phase 2
population modules (users / computers / groups) land in later prompts.
"""

from __future__ import annotations

from generator.generators import containers, domain, gpos, ous

__all__ = ["containers", "domain", "gpos", "ous"]
