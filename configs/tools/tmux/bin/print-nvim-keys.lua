-- print each normal mode key that has a description, one per line, then quit; used by show-vim-keys.sh

local function print_keys()
  for _, map in ipairs(vim.api.nvim_get_keymap("n")) do
    local has_description = map.desc ~= nil and map.desc ~= ""
    if has_description and not map.lhs:find("^<Plug>") then
      local key = map.lhs:gsub("^ ", "Space ")
      io.stdout:write(string.format("  %-16s %s\n", key, map.desc))
    end
  end
  vim.cmd("qa!")
end

-- some plugins set their keys on VimEnter, so wait until those have run
vim.api.nvim_create_autocmd("VimEnter", {
  callback = function()
    vim.schedule(print_keys)
  end,
})

-- .
