partdown 3
assembly "Rev D case" {
  use base = part("base.part")
  use lid = part("lid.part")
  use pcb = part("pcb.part")
  use door = part("door.part")
  use pack = part("pack.part")

  // All parts are drawn in place on the base's origin
  joint lid_on = fixed(base.origin, lid.origin, same_way: true)
  joint pcb_in = fixed(base.origin, pcb.origin, same_way: true)
  joint door_on = fixed(base.origin, door.origin, same_way: true)
  joint pack_in = fixed(base.origin, pack.origin, same_way: true)

  check no_collisions(sweep: [])
}
