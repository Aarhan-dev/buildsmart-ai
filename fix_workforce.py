with open("frontend/src/pages/Workforce.tsx", "r") as f:
    content = f.read()

content = content.replace('f"https://api.dicebear.com/7.x/avataaars/svg?seed={w.name}"', '`https://api.dicebear.com/7.x/avataaars/svg?seed=${w.name}`')

with open("frontend/src/pages/Workforce.tsx", "w") as f:
    f.write(content)
print("Fixed Workforce.tsx")
