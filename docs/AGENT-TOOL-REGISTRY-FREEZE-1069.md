# Freeze validated agent tool registry for catalog consistency

Freeze the validated tool mapping after catalog construction so accidental in-place registry changes cannot bypass constructor validation or desynchronize the advertised tool catalog. Applications must construct a new agent to change its tool selection.
