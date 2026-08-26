with open("frontend/src/components/ai/ZoneEditorModal.tsx", "r") as f:
    zem = f.read()

zem = zem.replace('const handleDeleteZone = async (id: number)', 'const handleDeleteZone = async (id: number | string)')

with open("frontend/src/components/ai/ZoneEditorModal.tsx", "w") as f:
    f.write(zem)

print("ZoneEditorModal fixed.")
