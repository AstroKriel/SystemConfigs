-- list of plugins for lazy.nvim
return {
  -- ----------------------------------------
  -- UI & appearance
  -- ----------------------------------------

  { -- Colorscheme: Catppuccin theme with transparent background
    "catppuccin/nvim",
    name = "catppuccin",
    priority = 1000, -- loaded early so it applies before other UI
    config = function()
      require("plugins.catppuccin")
    end,
  },

  { -- Show available keybindings with popup help
    "folke/which-key.nvim",
    event = "VimEnter",
    config = function()
      require("plugins.which-key")
    end,
  },

  -- ----------------------------------------
  -- File navigation & project tools
  -- ----------------------------------------

  { -- File explorer tree (we've set it to open on the RIGHT side)
    "nvim-tree/nvim-tree.lua",
    dependencies = { "nvim-tree/nvim-web-devicons" },
    config = function()
      require("plugins.nvim-tree") -- note: tree opens on the right
    end,
  },

  { -- Fuzzy finder: search files, buffers, text, LSP symbols, etc.
    "nvim-telescope/telescope.nvim",
    event = "VimEnter",
    dependencies = {
      "nvim-lua/plenary.nvim", -- async utility lib required by Telescope

      { -- Native fzf sorter (faster than Lua fallback)
        "nvim-telescope/telescope-fzf-native.nvim",
        build = "make",
        cond = function() return vim.fn.executable("make") == 1 end,
      },

      { -- Use Telescope for UI popups (e.g. LSP code actions)
        "nvim-telescope/telescope-ui-select.nvim",
      },
    },
    config = function()
      require("plugins.telescope")
    end,
  },

  -- ----------------------------------------
  -- Code intelligence: LSP, completion, syntax
  -- ----------------------------------------

  { -- Language Server Protocol (LSP) support for C++ and Python
    "neovim/nvim-lspconfig",
    dependencies = {
      { "williamboman/mason.nvim", opts = {} },               -- install LSPs
      { "williamboman/mason-lspconfig.nvim" },                -- bridge to lspconfig
      { "WhoIsSethDaniel/mason-tool-installer.nvim" },        -- auto-install configured LSPs
    },
    config = function()
      require("plugins.lsp") -- note: uses cmp_nvim_lsp for capabilities
    end,
  },

  { -- Autocompletion engine (used with LSP and snippets)
    "hrsh7th/nvim-cmp",
    dependencies = {
      "hrsh7th/cmp-nvim-lsp",   -- completion from LSP
      "hrsh7th/cmp-buffer",     -- completion from open buffers
      "hrsh7th/cmp-path",       -- completion from filesystem paths
      "L3MON4D3/LuaSnip",       -- snippet engine
    },
    config = function()
      require("plugins.cmp")
    end,
  },

  { -- Treesitter: better syntax highlighting and indentation
    "nvim-treesitter/nvim-treesitter",
    branch = "master", -- keeps the classic `nvim-treesitter.configs` API this config uses;
                        -- the `main` branch removed it in a rewrite
    build = ":TSUpdate", -- ensures parsers are up to date
    dependencies = {
      { -- syntax-aware motions and text objects (]m between functions, am/im, ...)
        "nvim-treesitter/nvim-treesitter-textobjects",
        branch = "master", -- must match the nvim-treesitter pin above: the `main`
                            -- branch dropped the `textobjects` config table
      },
    },
    config = function()
      require("plugins.treesitter")
    end,
  },

  { -- Diagnostics, quickfix and symbols as a navigable list
    "folke/trouble.nvim",
    dependencies = { "nvim-tree/nvim-web-devicons" },
    event = "VeryLazy", -- not `cmd = "Trouble"`: the keymaps live in the config
                        -- below, which would then never run until first use
    config = function()
      require("plugins.trouble")
    end,
  },

  -- ----------------------------------------
  -- EDITING ENHANCEMENTS
  -- ----------------------------------------

  { -- comment toggling
    "numToStr/Comment.nvim",
    event = "VeryLazy",
    config = function()
      require("plugins.comment")
    end,
  },

  { -- better "around/inside" text objects
    "nvim-mini/mini.ai",
    version = "*",
    config = function()
      require("mini.ai").setup()
    end,
  },

  { -- surround editing
    "nvim-mini/mini.surround",
    version = "*",
    config = function()
      require("mini.surround").setup()
    end,
  },

  { -- per-directory session persistence: which files/splits were open, paired with tmux-resurrect's cwd restore
    "nvim-mini/mini.sessions",
    version = "*",
    config = function()
      require("mini.sessions").setup({
        directory = "", -- local (per-directory) sessions only, no global session store
        autoread = true, -- restore Session.vim automatically when nvim opens with no file arguments
      })
      -- mini.sessions never auto-creates a session; this bootstraps the first local one per directory.
      -- Passing the configured local filename (rather than nil) is required here: nil means "currently
      -- read session", which does not exist yet on a fresh directory with nothing loaded.
      vim.api.nvim_create_user_command("SessionWrite", function()
        require("mini.sessions").write(require("mini.sessions").config.file)
      end, {})
    end,
  },
}

-- .