local treesitter = require("nvim-treesitter")

-- ----------------------------------------
-- PARSERS
-- ----------------------------------------

-- installed ahead of time; the parser of any other language is installed when a file first needs it
local languages = {
  "c", "cpp", "python", "lua", "vim", "vimdoc", "bash", "markdown", "markdown_inline",
}

-- vim's own highlighting stays on for latex: the latex plugin finds math and environments through it
local skipped_languages = { "latex" }

-- the treesitter indentation is worse than vim's own for these
local vim_indented_languages = { "python" }

-- parsers are compiled on this machine; without the tool for it, only those that ship with neovim are used
local can_install = vim.fn.executable("tree-sitter") == 1
if can_install then
  treesitter.install(languages)
else
  vim.schedule(function()
    vim.notify("treesitter: install `tree-sitter-cli` to highlight more languages", vim.log.levels.WARN)
  end)
end

-- ----------------------------------------
-- TEXT OBJECTS
-- ----------------------------------------
-- `move` is the main win in a large C++ codebase: ]m / [m step between
-- function definitions and ]] / [[ between classes, which beats scrolling
-- through thousand-line headers.
--
-- `select` deliberately avoids `af`/`if`: mini.ai already owns those for
-- function *calls*, and the two-character map would shadow it. Functions
-- are on `am`/`im` (m for method) instead. mini.ai keeps `a` (argument),
-- `b` (brackets), `f` (call), `q` (quotes) and `t` (tag).

require("nvim-treesitter-textobjects").setup({
  select = { lookahead = true }, -- jump forward to the next object if not inside one
  move = { set_jumps = true }, -- record jumps, so <C-o> walks back
})

local select_keys = {
  ["am"] = "@function.outer",
  ["im"] = "@function.inner",
  ["ac"] = "@class.outer",
  ["ic"] = "@class.inner",
  ["al"] = "@loop.outer",
  ["il"] = "@loop.inner",
  ["ak"] = "@conditional.outer",
  ["ik"] = "@conditional.inner",
  ["a/"] = "@comment.outer",
}

local move_keys = {
  goto_next_start     = { ["]m"] = "@function.outer", ["]]"] = "@class.outer" },
  goto_next_end       = { ["]M"] = "@function.outer", ["]["] = "@class.outer" },
  goto_previous_start = { ["[m"] = "@function.outer", ["[["] = "@class.outer" },
  goto_previous_end   = { ["[M"] = "@function.outer", ["[]"] = "@class.outer" },
}

local swap_keys = {
  swap_next     = { ["<leader>na"] = "@parameter.inner" },
  swap_previous = { ["<leader>pa"] = "@parameter.inner" },
}

-- buffer-local, because the file types that ship with neovim set `]]` and `]m` in each buffer themselves;
-- only where the language has text objects, so that the others keep the keys they came with
local function set_text_object_keys(buf)
  local function map(modes, key, module_name, action, capture)
    vim.keymap.set(modes, key, function()
      require("nvim-treesitter-textobjects." .. module_name)[action](capture, "textobjects")
    end, { buffer = buf, desc = action:gsub("_", " ") .. " " .. capture })
  end
  for key, capture in pairs(select_keys) do
    map({ "x", "o" }, key, "select", "select_textobject", capture)
  end
  for action, keys in pairs(move_keys) do
    for key, capture in pairs(keys) do
      map({ "n", "x", "o" }, key, "move", action, capture)
    end
  end
  for action, keys in pairs(swap_keys) do
    for key, capture in pairs(keys) do
      map("n", key, "swap", action, capture)
    end
  end
end

-- ----------------------------------------
-- HIGHLIGHTING AND INDENTATION
-- ----------------------------------------

local function start(buf, language)
  if not (vim.api.nvim_buf_is_valid(buf) and vim.treesitter.language.add(language)) then
    return
  end
  vim.treesitter.start(buf, language)
  if not vim.list_contains(vim_indented_languages, language) then
    vim.bo[buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
  end
  if #vim.treesitter.query.get_files(language, "textobjects") > 0 then
    set_text_object_keys(buf)
  end
end

vim.api.nvim_create_autocmd("FileType", {
  group = vim.api.nvim_create_augroup("user-treesitter", { clear = true }),
  callback = function(event)
    local language = vim.treesitter.language.get_lang(event.match)
    if not language or vim.list_contains(skipped_languages, language) then
      return
    end
    local must_install = can_install
      and vim.list_contains(treesitter.get_available(), language)
      and not vim.list_contains(treesitter.get_installed("parsers"), language)
    if must_install then
      treesitter.install(language):await(vim.schedule_wrap(function() start(event.buf, language) end))
    else
      start(event.buf, language)
    end
  end,
})

-- .
