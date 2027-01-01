require("config.options")
require("config.keybindings")

local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not (vim.uv or vim.loop).fs_stat(lazypath) then
  local out = vim.fn.system({
    "git",
    "clone",
    "--filter=blob:none",
    "--branch=stable",
    "https://github.com/folke/lazy.nvim.git",
    lazypath,
  })
  if vim.v.shell_error ~= 0 then
    error("Failed to clone lazy.nvim:\n" .. out)
  end
end
vim.opt.rtp:prepend(lazypath)

-- when a plugin is missing, lazy installs it at start, then rewrites the lock file with the versions that this machine
-- has; where plugins are out of date, that replaces the versions of the repo, and `:Lazy restore` then keeps the old ones
local lock_path = vim.fn.stdpath("config") .. "/lazy-lock.json"

local function read_lock_file()
  local file = io.open(lock_path, "r")
  if not file then
    return ""
  end
  local text = file:read("*a")
  file:close()
  return text
end

-- put back the version of each plugin that was in the lock file before; a plugin that is new to it stays
local function keep_locked_versions(text_before)
  local text_after = read_lock_file()
  local locked_versions = {}
  for name, version in text_before:gmatch('"([^"]+)": (%b{})') do
    locked_versions[name] = version
  end
  local text_kept = text_after:gsub('"([^"]+)": (%b{})', function(name, version)
    return ('"%s": %s'):format(name, locked_versions[name] or version)
  end)
  if text_kept == text_after then
    return
  end
  local file = assert(io.open(lock_path, "w"))
  file:write(text_kept)
  file:close()
  require("lazy.manage.lock")._loaded = false -- lazy reads the file once, so make it read the file again
end

local lock_text = read_lock_file()
require("lazy").setup(require("config.plugins"), { lockfile = lock_path })
keep_locked_versions(lock_text)

-- .