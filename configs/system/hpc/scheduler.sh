##
## === SCHEDULER
##

## Slurm comes first: some Slurm clusters also have `qstat`, for people used to PBS, but only Slurm has `squeue`.
if command -v squeue >/dev/null 2>&1; then
    alias sme='squeue -u $USER'
    alias swatch='watch -n 30 squeue -u $USER'
elif command -v qstat >/dev/null 2>&1; then
    alias qme='qstat -u $USER'
    alias qwatch='watch -n 30 qstat -u $USER'
fi

## .
