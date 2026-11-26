"""Physics simulation views for the Isaac Sim core prims RoboDojo uses, on Isaac Sim 5 and 6.

Isaac Sim 6 does not parse USD edits made between steps (the objects RoboDojo spawns on every
reset) until the next step, so a tensor view created on a freshly spawned body has no backend.
``SimulationManager.get_physics_sim_view()`` -- which the core prims call when they create their
views -- is wrapped to flush pending USD changes to PhysX first. On Isaac Sim 5 the flush is a
no-op because nothing is pending.

If Isaac Sim's SimulationManager has no view at all (it does not initialize physics under Isaac
Lab 3), the views SimulationManager.initialize_physics would have created are created here.
"""

_INSTALLED = False


def _flush_usd_changes():
    try:
        from omni.physx import get_physx_simulation_interface

        get_physx_simulation_interface().flush_changes()
    except Exception:
        pass


def _install(SimulationManager):
    global _INSTALLED
    if _INSTALLED:
        return
    original = SimulationManager.get_physics_sim_view.__func__

    def get_physics_sim_view(cls):
        _flush_usd_changes()
        return original(cls)

    SimulationManager.get_physics_sim_view = classmethod(get_physics_sim_view)
    _INSTALLED = True


def get_physics_sim_view():
    from isaacsim.core.simulation_manager import SimulationManager

    _install(SimulationManager)
    view = SimulationManager.get_physics_sim_view()
    if view is not None and view.is_valid:
        return view
    import omni.physics.tensors
    import omni.usd

    stage_id = omni.usd.get_context().get_stage_id()
    try:
        view = omni.physics.tensors.create_simulation_view(SimulationManager.get_backend(), stage_id=stage_id)
        warp_view = omni.physics.tensors.create_simulation_view("warp", stage_id=stage_id)
    except Exception:
        # Physics has not started yet (before the first reset); SimulationManager also returns
        # None at this point on Isaac Sim 5.
        return None
    view.set_subspace_roots("/")
    warp_view.set_subspace_roots("/")
    SimulationManager._physics_sim_view = view
    SimulationManager._physics_sim_view__warp = warp_view
    return view
