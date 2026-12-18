-- ports.lua: print every input port and field, and the memory regions, then quit.
for tag, port in pairs(manager.machine.ioport.ports) do
  for name, field in pairs(port.fields) do
    print(string.format("PORT %s | %s | mask %x", tag, name, field.mask))
  end
end
for tag, r in pairs(manager.machine.memory.regions) do
  print(string.format("REGION %s %x", tag, r.size))
end
for tag, b in pairs(manager.machine.memory.banks) do
  print(string.format("BANK %s", tag))
end
manager.machine:exit()
