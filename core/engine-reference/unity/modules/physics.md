# Unity 6.3 LTS — Physics Module Reference

**Last verified:** 2026-12-05

## Unity 6 API Renames (Mandatory)
- Use `rb.linearVelocity` (NOT `rb.velocity`) and `rb.linearDamping` / `rb.angularDamping` (NOT `drag` / `angularDrag`) on both `Rigidbody` and `Rigidbody2D`.
- Mutate physics state inside `FixedUpdate()` (`Time.fixedDeltaTime`), enabling `RigidbodyInterpolation.Interpolate` on player/camera targets so high-refresh monitors (`120Hz+`) render smoothly.

## Zero-Allocation Queries
```csharp
private readonly RaycastHit[] _hits = new RaycastHit[16];

private int ProbeGround(Vector3 origin, float dist, LayerMask mask)
{
    return Physics.RaycastNonAlloc(origin, Vector3.down, _hits, dist, mask, QueryTriggerInteraction.Ignore);
}
```
- For large batches (`100+` raycasts/overlaps per tick), schedule `RaycastCommand` / `OverlapSphereCommand` via the C# Job System + Burst.
- Configure the **Layer Collision Matrix** in `ProjectSettings/DynamicsManager.asset` so VFX/UI/trigger layers never evaluate unnecessary broadphase pairs.

**Sources:** https://docs.unity3d.com/6000.0/Documentation/Manual/PhysicsSection.html
