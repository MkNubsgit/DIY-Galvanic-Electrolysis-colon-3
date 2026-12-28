partdown 3
assembly "Compact PCB case" {
  use base = part("base.part")
  use lid = part("lid.part")
  use pcb = part("pcb.part")
  use holder = part("holder.part")

  // All parts are drawn in place, so each sits on the base's origin
  joint lid_on = fixed(base.origin, lid.origin, same_way: true)
  joint pcb_in = fixed(base.origin, pcb.origin, same_way: true)
  joint holder_in = fixed(base.origin, holder.origin, same_way: true)

  check no_collisions(sweep: [])
}
