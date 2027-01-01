##
## === FREQUENTLY VISITED DIRECTORIES
##

create_alias_if_present --var DDWN --alias ddwn --dir "$DHOME/Downloads"

create_alias_if_present --var DREPOS --alias drepos --dir "$DHOME/repos"

create_alias_if_present --var DNOTES --alias dnotes --dir "$DREPOS/Notes"
create_alias_if_present --var DPNOTES --alias dpnotes --dir "$DNOTES/projects"
create_alias_if_present --var DSNOTES --alias dsnotes --dir "$DNOTES/systems"
create_alias_if_present --var DASGARD --alias dasgard --dir "$DREPOS/Asgard"

create_alias_if_present --var DCODES --alias dcodes --dir "$DREPOS/codebases"
create_alias_if_present --var DQUOKKA --alias dquokka --dir "$DCODES/quokka"
create_alias_if_present --var DPENCIL --alias dpencil --dir "$DCODES/pencil-code"

create_alias_if_present --var DTOOLS --alias dtools --dir "$DREPOS/tools"

create_alias_if_present --var DSYS --alias dsys --dir "$DREPOS/system"
create_alias_if_present --var DSCONFIGS --alias dsconfigs --dir "$DSYS/SystemConfigs"

create_alias_if_present --var DTEACH --alias dteach --dir "$DREPOS/teaching"
create_alias_if_present --var DBITES --alias dbites --dir "$DTEACH/BiteSizePython"

##
## === DATA FOLDERS OF MY TOOLS
##

## each tool reads its settings and data from the folder named here
DTOOLS_SUBMODULES="$DREPOS/tools/DevTools/submodules"
[[ -d "$DTOOLS_SUBMODULES/arXivScraper-worktrees/nkriel-config" ]] && export ARXIVSCRAPER_ROOT="$DTOOLS_SUBMODULES/arXivScraper-worktrees/nkriel-config"
[[ -d "$DTOOLS_SUBMODULES/BibLookup" ]] && export BIBLOOKUP_ROOT="$DTOOLS_SUBMODULES/BibLookup"
unset DTOOLS_SUBMODULES

## .
