-- vimtex reads these when a tex file opens, so they are set before it loads. The keys are its own:
-- `\ll` compiles on every save, `\lv` shows the pdf at the cursor, and which-key lists the rest after `\l`.

-- on a machine without zathura, `\lv` opens the default pdf viewer of the desktop
if vim.fn.executable("zathura") == 1 then
  vim.g.vimtex_view_method = "zathura"
end

-- papers nearly always have warnings, such as a line that is too wide; only errors open the list by themselves
vim.g.vimtex_quickfix_open_on_warning = 0

-- .
