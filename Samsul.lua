local HttpService  = game:GetService("HttpService")
local Players      = game:GetService("Players")
local CoreGui      = game:GetService("CoreGui")
local TweenService = game:GetService("TweenService")
local lp           = Players.LocalPlayer
local key = (getgenv and getgenv().script_key) or (getrenv and getrenv().script_key) or ""
local function getExecutorName()
  if identifyexecutor then
    local ok, name = pcall(identifyexecutor)
    if ok and name then return tostring(name) end
  end
  if KRNL_LOADED then return "Krnl" end
  if syn then return "Synapse X" end
  if fluxus then return "Fluxus" end
  if DELTA_LOADED then return "Delta" end
  if isourclosure then return "Script-Ware" end
  if VELOCITY_LOADED then return "Velocity" end
  if Xeno then return "Xeno" end
  if XENO_LOADED then return "Xeno" end
  if getexecutorname then
    local ok, name = pcall(getexecutorname)
    if ok and name then return tostring(name) end
  end
  if http and http.request then return "Velocity/JJSploit" end
  if request then
    if DELTA_LOADED then return "Delta" end
    if Wave then return "Wave" end
    if isourclosure then return "Potassium/ScriptWare" end
    return "Unknown (request)" end
  return "Unknown"
end
local function httpRequest(url, method, headers, body)
  if http and http.request then
    local ok, res = pcall(http.request, {
      Url = url, Method = method,
      Headers = headers, Body = body
    })
    if ok and res then return res.Body end
  end
  if request then
    local ok, res = pcall(request, {
      Url = url, Method = method,
      Headers = headers, Body = body
    })
    if ok and res then return res.Body end
  end
  if syn and syn.request then
    local ok, res = pcall(syn.request, {
      Url = url, Method = method,
      Headers = headers, Body = body
    })
    if ok and res then return res.Body end
  end
  if KRNL_LOADED and http_request then
    local ok, res = pcall(http_request, {
      Url = url, Method = method,
      Headers = headers, Body = body
    })
    if ok and res then return res.Body end
  end
  local HttpService = game:GetService("HttpService")
  return HttpService:PostAsync(url, body, Enum.HttpContentType.ApplicationJson)
end
local function getHWID()
  local ok, id = pcall(function()
    return game:GetService("RbxAnalyticsService"):GetClientId()
  end)
  local baseId
  if ok and id and #id > 4 then
    baseId = id
  else
    baseId = tostring(lp.UserId).."_"..tostring(game.PlaceId)
  end
  return baseId.."_"..getExecutorName()
end
local RunService = game:GetService("RunService")

local LOGO_ID = "rbxassetid://77482003578660"
local WHITE = Color3.new(1, 1, 1)
local nsk = NumberSequenceKeypoint.new

local function make(class, props)
  local inst = Instance.new(class)
  local parent = props.Parent
  props.Parent = nil
  for k, v in pairs(props) do
    inst[k] = v
  end
  inst.Parent = parent
  return inst
end

local function tween(obj, time, props, style, dir, delay)
  local info = TweenInfo.new(time, style or Enum.EasingStyle.Quint, dir or Enum.EasingDirection.Out, 0, false, delay or 0)
  local t = TweenService:Create(obj, info, props)
  t:Play()
  return t
end

local function createNotif(title, message, color, duration)
  duration = duration or 5
  color = color or Color3.fromRGB(0, 200, 80)

  local old = CoreGui:FindFirstChild("WarpahNotif")
  if old then old:Destroy() end

  local gui = make("ScreenGui", {
    Name = "WarpahNotif",
    ResetOnSpawn = false,
    DisplayOrder = 999,
    IgnoreGuiInset = true,
    Parent = CoreGui,
  })

  local INK = Color3.fromRGB(7, 7, 31)
  local BG = Color3.fromRGB(15, 16, 56):Lerp(color, 0.08)
  local ITEM = BG:Lerp(color, 0.12)
  local TEXT = Color3.fromRGB(244, 241, 255)
  local SUB = Color3.fromRGB(182, 179, 224)
  local C2 = color:Lerp(WHITE, 0.4)
  local h, s, v = color:ToHSV()
  local C3 = Color3.fromHSV((h + 0.12) % 1, s, v)

  local CARD_W, CARD_H = 330, 150
  local SHOW_Y, HIDE_Y = 16, -(CARD_H + 20)

  local card = make("CanvasGroup", {
    Name = "Card",
    Size = UDim2.fromOffset(CARD_W, CARD_H),
    Position = UDim2.new(0.5, -CARD_W / 2, 0, HIDE_Y),
    BackgroundColor3 = BG,
    GroupTransparency = 1,
    Parent = gui,
  })
  make("UICorner", { CornerRadius = UDim.new(0, 18), Parent = card })
  local stroke = make("UIStroke", { Color = color, Thickness = 3, Transparency = 0.05, Parent = card })
  local strokeGrad = make("UIGradient", {
    Transparency = NumberSequence.new({ nsk(0, 0), nsk(0.5, 0.85), nsk(1, 0) }),
    Parent = stroke,
  })
  local cardScale = make("UIScale", { Scale = 0.9, Parent = card })

  local glow = make("Frame", {
    Size = UDim2.new(1, 0, 0, 80),
    BackgroundColor3 = color,
    BorderSizePixel = 0,
    Parent = card,
  })
  make("UIGradient", { Rotation = 90, Transparency = NumberSequence.new(0.86, 1), Parent = glow })

  local sweep = make("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.new(-0.3, 0, 0.5, 0),
    Size = UDim2.new(0, 60, 2, 0),
    Rotation = 20,
    BackgroundColor3 = WHITE,
    BackgroundTransparency = 0.88,
    BorderSizePixel = 0,
    ZIndex = 5,
    Parent = card,
  })
  make("UIGradient", {
    Transparency = NumberSequence.new({ nsk(0, 1), nsk(0.5, 0), nsk(1, 1) }),
    Parent = sweep,
  })

  local LX, LY = 44, 44

  local pulse = make("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.fromOffset(LX, LY),
    Size = UDim2.fromOffset(42, 42),
    BackgroundTransparency = 1,
    Parent = card,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = pulse })
  local pulseStroke = make("UIStroke", { Color = C3, Thickness = 2, Transparency = 1, Parent = pulse })

  local logoHolder = make("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.fromOffset(LX - 40, LY),
    Size = UDim2.fromOffset(42, 42),
    Rotation = -90,
    BackgroundColor3 = ITEM,
    Parent = card,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = logoHolder })
  make("UIStroke", { Color = INK, Thickness = 3, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = logoHolder })
  local logo = make("ImageLabel", {
    Size = UDim2.fromScale(1, 1),
    BackgroundTransparency = 1,
    Image = LOGO_ID,
    ScaleType = Enum.ScaleType.Crop,
    Parent = logoHolder,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = logo })
  local logoScale = make("UIScale", { Scale = 0.6, Parent = logoHolder })

  local ring = make("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.fromOffset(LX, LY),
    Size = UDim2.fromOffset(52, 52),
    BackgroundTransparency = 1,
    Parent = card,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = ring })
  local ringStroke = make("UIStroke", { Color = C2, Thickness = 3, Transparency = 1, Parent = ring })
  local ringGrad = make("UIGradient", {
    Transparency = NumberSequence.new({ nsk(0, 0), nsk(0.4, 0), nsk(0.6, 1), nsk(1, 1) }),
    Parent = ringStroke,
  })

  local titleLabel = make("TextLabel", {
    BackgroundTransparency = 1,
    Position = UDim2.fromOffset(104, 20),
    Size = UDim2.new(1, -100, 0, 22),
    Text = title,
    MaxVisibleGraphemes = 0,
    TextColor3 = TEXT,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextTruncate = Enum.TextTruncate.AtEnd,
    Font = Enum.Font.GothamBold,
    TextSize = 18,
    Parent = card,
  })
  local msgLabel = make("TextLabel", {
    BackgroundTransparency = 1,
    Position = UDim2.fromOffset(104, 44),
    Size = UDim2.new(1, -100, 0, 30),
    Text = message,
    TextColor3 = C2,
    TextTransparency = 1,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Top,
    TextWrapped = true,
    Font = Enum.Font.GothamMedium,
    TextSize = 11,
    Parent = card,
  })

  local divider = make("Frame", {
    Position = UDim2.fromOffset(18, 78),
    Size = UDim2.new(0, 0, 0, 2),
    BackgroundColor3 = INK,
    BorderSizePixel = 0,
    Parent = card,
  })

  local holder = make("Frame", {
    BackgroundTransparency = 1,
    Position = UDim2.fromOffset(18, 92),
    Size = UDim2.new(1, -36, 0, 40),
    Parent = card,
  })
  local status = make("TextLabel", {
    BackgroundTransparency = 1,
    Size = UDim2.new(1, -50, 0, 16),
    Text = "",
    TextColor3 = TEXT,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextTruncate = Enum.TextTruncate.AtEnd,
    Font = Enum.Font.GothamBold,
    TextSize = 12,
    Parent = holder,
  })
  local percent = make("TextLabel", {
    BackgroundTransparency = 1,
    AnchorPoint = Vector2.new(1, 0),
    Position = UDim2.new(1, 0, 0, 0),
    Size = UDim2.fromOffset(50, 16),
    Text = "0%",
    TextColor3 = C2,
    TextXAlignment = Enum.TextXAlignment.Right,
    Font = Enum.Font.Code,
    TextSize = 14,
    Parent = holder,
  })
  local bar = make("Frame", {
    Position = UDim2.fromOffset(0, 24),
    Size = UDim2.new(1, 0, 0, 12),
    BackgroundColor3 = INK,
    BorderSizePixel = 0,
    Parent = holder,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = bar })
  make("UIStroke", { Color = INK, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = bar })
  local fill = make("Frame", {
    Size = UDim2.new(0, 0, 1, 0),
    BackgroundColor3 = color,
    BorderSizePixel = 0,
    ClipsDescendants = true,
    Parent = bar,
  })
  make("UICorner", { CornerRadius = UDim.new(1, 0), Parent = fill })
  local shine = make("Frame", {
    AnchorPoint = Vector2.new(1, 0),
    Size = UDim2.new(0, 70, 1, 0),
    BackgroundColor3 = C2,
    BackgroundTransparency = 0.3,
    BorderSizePixel = 0,
    Parent = fill,
  })
  make("UIGradient", {
    Transparency = NumberSequence.new({ nsk(0, 1), nsk(0.5, 0.2), nsk(1, 1) }),
    Parent = shine,
  })
  local head = make("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.new(0, 0, 0.5, 0),
    Size = UDim2.fromOffset(16, 16),
    BackgroundColor3 = C2,
    BorderSizePixel = 0,
    ZIndex = 2,
    Parent = bar,
  })
  make("UICorner", { CornerRadius = UDim.new(0, 5), Parent = head })
  make("UIStroke", { Color = INK, Thickness = 2, ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Parent = head })

  local t0 = os.clock()
  local conn
  conn = RunService.RenderStepped:Connect(function(dt)
    local t = os.clock() - t0
    ringGrad.Rotation = (ringGrad.Rotation + dt * 320) % 360
    strokeGrad.Rotation = (strokeGrad.Rotation + dt * 70) % 360

    local sw = (t % 2.4) / 1.2
    sweep.Position = UDim2.new(-0.3 + math.min(sw, 1) * 1.6, 0, 0.5, 0)

    local p = (t % 1.6) / 1.6
    local d = 42 + p * 26
    pulse.Size = UDim2.fromOffset(d, d)
    pulseStroke.Transparency = 0.3 + p * 0.7

    local a = math.clamp(t / duration, 0, 1)
    local eased = a < 0.5 and 2 * a * a or 1 - ((-2 * a + 2) ^ 2) / 2
    fill.Size = UDim2.new(eased, 0, 1, 0)
    head.Position = UDim2.new(eased, 0, 0.5, 0)
    head.Rotation = eased * 360
    shine.Position = UDim2.new((t * 0.7) % 1.6, 0, 0, 0)
    percent.Text = math.floor(eased * 100 + 0.5) .. "%"

    local left = math.max(0, math.ceil(duration - t))
    status.Text = "Menutup dalam " .. left .. "s"
  end)
  gui.Destroying:Connect(function()
    if conn then conn:Disconnect() end
  end)

  tween(card, 0.55, { Position = UDim2.new(0.5, -CARD_W / 2, 0, SHOW_Y) }, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
  tween(card, 0.4, { GroupTransparency = 0 }, Enum.EasingStyle.Quad)
  tween(cardScale, 0.55, { Scale = 1 }, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
  tween(logoHolder, 0.7, { Position = UDim2.fromOffset(LX, LY), Rotation = 0 }, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0.15)
  tween(logoScale, 0.7, { Scale = 1 }, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0.15)
  tween(ringStroke, 0.4, { Transparency = 0 }, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0.6)
  tween(titleLabel, 0.6, { Position = UDim2.fromOffset(86, 20) }, Enum.EasingStyle.Quint, Enum.EasingDirection.Out, 0.3)
  tween(msgLabel, 0.6, { Position = UDim2.fromOffset(86, 44), TextTransparency = 0 }, Enum.EasingStyle.Quint, Enum.EasingDirection.Out, 0.6)
  tween(divider, 0.8, { Size = UDim2.new(1, -36, 0, 2) }, Enum.EasingStyle.Quint, Enum.EasingDirection.Out, 0.5)
  task.spawn(function()
    task.wait(0.3)
    local n = utf8.len(title) or #title
    for i = 1, n do
      if not titleLabel.Parent then return end
      titleLabel.MaxVisibleGraphemes = i
      task.wait(math.min(0.035, 0.6 / math.max(n, 1)))
    end
    titleLabel.MaxVisibleGraphemes = -1
  end)

  task.delay(duration, function()
    if gui and gui.Parent then
      tween(logoScale, 0.25, { Scale = 1.15 }, Enum.EasingStyle.Quad)
      tween(card, 0.3, { GroupTransparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
      tween(cardScale, 0.35, { Scale = 1.05 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
      local out = tween(card, 0.35, { Position = UDim2.new(0.5, -CARD_W / 2, 0, HIDE_Y) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
      out.Completed:Connect(function() gui:Destroy() end)
    end
  end)

  return gui
end

local function notif(title, msg, hex, dur)
  pcall(function()
    createNotif(title, msg, Color3.fromRGB(hex[1], hex[2], hex[3]), dur)
  end)
end

local KG_FREE_URL = "https://www.warpahexplo.asia/free"
local function warpahKeyGui(check, firstMsg)
  local TS = game:GetService("TweenService")
  local RS = game:GetService("RunService")
  local DISCORD = "https://discord.gg/5pCWW8PV7S"
  local FREE = KG_FREE_URL
  local BG = "rbxassetid://109989528890743"
  local LOGO = "rbxassetid://77482003578660"
  local INK = Color3.fromRGB(10, 3, 18)
  local CARD = Color3.fromRGB(20, 8, 34)
  local ITEM = Color3.fromRGB(46, 18, 72)
  local ITEM_HOVER = Color3.fromRGB(72, 28, 106)
  local PINK = Color3.fromRGB(255, 90, 160)
  local ORANGE = Color3.fromRGB(255, 170, 60)
  local PURPLE = Color3.fromRGB(150, 100, 255)
  local TEXT = Color3.fromRGB(255, 240, 248)
  local SUB = Color3.fromRGB(214, 170, 204)
  local RED = Color3.fromRGB(255, 99, 120)
  local GREEN = Color3.fromRGB(61, 220, 151)
  local WHITE = Color3.new(1, 1, 1)
  local R = 18
  local PAD = 18

  local function mk(class, props)
    local o = Instance.new(class)
    local p = props.Parent
    props.Parent = nil
    for k, v in pairs(props) do o[k] = v end
    o.Parent = p
    return o
  end

  local function tw(o, t, props)
    local x = TS:Create(o, TweenInfo.new(t, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), props)
    x:Play()
    return x
  end

  local function corner(o, r)
    mk("UICorner", { CornerRadius = UDim.new(0, r), Parent = o })
  end

  local function stroke(o, c, t, tr)
    return mk("UIStroke", {
      Color = c,
      Thickness = t or 2,
      Transparency = tr or 0,
      ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
      Parent = o,
    })
  end

  local NEON = ColorSequence.new({
    ColorSequenceKeypoint.new(0, PINK),
    ColorSequenceKeypoint.new(0.33, ORANGE),
    ColorSequenceKeypoint.new(0.66, PURPLE),
    ColorSequenceKeypoint.new(1, PINK),
  })

  local function parentGui()
    if gethui then
      local ok, h = pcall(gethui)
      if ok and h then return h end
    end
    local ok, cg = pcall(function() return game:GetService("CoreGui") end)
    if ok and cg then
      local w = pcall(function()
        local f = Instance.new("Folder")
        f.Parent = cg
        f:Destroy()
      end)
      if w then return cg end
    end
    return game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
  end

  local root = parentGui()
  local old = root:FindFirstChild("WarpahKeyGui")
  if old then old:Destroy() end

  local screen = mk("ScreenGui", {
    Name = "WarpahKeyGui",
    ResetOnSpawn = false,
    IgnoreGuiInset = true,
    DisplayOrder = 1000,
    ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
    Parent = root,
  })

  local dim = mk("Frame", {
    Size = UDim2.fromScale(1, 1),
    BackgroundColor3 = INK,
    BackgroundTransparency = 1,
    BorderSizePixel = 0,
    Parent = screen,
  })
  tw(dim, 0.4, { BackgroundTransparency = 0.4 })

  local vp = workspace.CurrentCamera and workspace.CurrentCamera.ViewportSize or Vector2.new(800, 600)
  local W = math.min(380, vp.X - 40)
  local H = 280

  local holder = mk("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.fromScale(0.5, 0.5),
    Size = UDim2.fromOffset(W, H),
    BackgroundTransparency = 1,
    Parent = dim,
  })
  local scale = mk("UIScale", { Scale = 0.85, Parent = holder })
  tw(scale, 0.45, { Scale = 1 })

  local grads = {}
  local function glowLayer(thick, tr)
    local f = mk("Frame", {
      Size = UDim2.fromScale(1, 1),
      BackgroundTransparency = 1,
      Parent = holder,
    })
    corner(f, R)
    local st = stroke(f, WHITE, thick, tr)
    table.insert(grads, mk("UIGradient", { Color = NEON, Parent = st }))
    return st
  end
  local glowOuter = glowLayer(12, 0.9)
  local glowInner = glowLayer(6, 0.75)

  local card = mk("Frame", {
    Size = UDim2.fromScale(1, 1),
    BackgroundColor3 = CARD,
    BorderSizePixel = 0,
    Parent = holder,
  })
  corner(card, R)
  local neon = stroke(card, WHITE, 2.5, 0)
  table.insert(grads, mk("UIGradient", { Color = NEON, Parent = neon }))

  local inner = mk("CanvasGroup", {
    Size = UDim2.fromScale(1, 1),
    BackgroundColor3 = CARD,
    BorderSizePixel = 0,
    Parent = card,
  })
  corner(inner, R)

  mk("ImageLabel", {
    Size = UDim2.fromScale(1, 1),
    BackgroundTransparency = 1,
    Image = BG,
    ImageTransparency = 0.3,
    ScaleType = Enum.ScaleType.Crop,
    ZIndex = 1,
    Parent = inner,
  })

  local shade = mk("Frame", {
    Size = UDim2.fromScale(1, 1),
    BackgroundColor3 = INK,
    BackgroundTransparency = 0.2,
    BorderSizePixel = 0,
    ZIndex = 2,
    Parent = inner,
  })
  mk("UIGradient", {
    Rotation = 90,
    Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0) }),
    Parent = shade,
  })

  local sweep = mk("Frame", {
    AnchorPoint = Vector2.new(0.5, 0.5),
    Position = UDim2.new(-0.3, 0, 0.5, 0),
    Size = UDim2.new(0, 50, 2, 0),
    Rotation = 20,
    BackgroundColor3 = WHITE,
    BackgroundTransparency = 0.92,
    BorderSizePixel = 0,
    ZIndex = 2,
    Parent = inner,
  })
  mk("UIGradient", {
    Transparency = NumberSequence.new({
      NumberSequenceKeypoint.new(0, 1),
      NumberSequenceKeypoint.new(0.5, 0),
      NumberSequenceKeypoint.new(1, 1),
    }),
    Parent = sweep,
  })

  local logo = mk("ImageLabel", {
    Position = UDim2.fromOffset(PAD, PAD),
    Size = UDim2.fromOffset(44, 44),
    BackgroundColor3 = ITEM,
    Image = LOGO,
    ScaleType = Enum.ScaleType.Crop,
    ZIndex = 3,
    Parent = inner,
  })
  corner(logo, 12)
  stroke(logo, PINK, 1.5, 0.3)

  mk("TextLabel", {
    Position = UDim2.fromOffset(PAD + 56, PAD + 2),
    Size = UDim2.new(1, -(PAD + 56) - 50, 0, 22),
    BackgroundTransparency = 1,
    RichText = true,
    Text = 'Warpah<font color="#ff5aa0">Exploits</font>',
    TextColor3 = TEXT,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Center,
    Font = Enum.Font.GothamBold,
    TextSize = 18,
    ZIndex = 3,
    Parent = inner,
  })

  mk("TextLabel", {
    Position = UDim2.fromOffset(PAD + 56, PAD + 26),
    Size = UDim2.new(1, -(PAD + 56) - 50, 0, 16),
    BackgroundTransparency = 1,
    Text = "Masukkan key untuk melanjutkan",
    TextColor3 = SUB,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Center,
    TextTruncate = Enum.TextTruncate.AtEnd,
    Font = Enum.Font.GothamMedium,
    TextSize = 12,
    ZIndex = 3,
    Parent = inner,
  })

  local closeBtn = mk("TextButton", {
    AnchorPoint = Vector2.new(1, 0),
    Position = UDim2.new(1, -PAD, 0, PAD),
    Size = UDim2.fromOffset(28, 28),
    BackgroundColor3 = INK,
    BackgroundTransparency = 0.15,
    AutoButtonColor = true,
    Text = "X",
    TextColor3 = TEXT,
    Font = Enum.Font.GothamBold,
    TextSize = 12,
    ZIndex = 4,
    Parent = inner,
  })
  corner(closeBtn, 14)
  stroke(closeBtn, PINK, 1.5, 0.4)

  local inputWrap = mk("Frame", {
    Position = UDim2.fromOffset(PAD, 80),
    Size = UDim2.new(1, -PAD * 2, 0, 42),
    BackgroundColor3 = INK,
    BackgroundTransparency = 0.25,
    BorderSizePixel = 0,
    ZIndex = 3,
    Parent = inner,
  })
  corner(inputWrap, 10)
  local inputStroke = stroke(inputWrap, ITEM_HOVER, 1.5, 0)

  local box = mk("TextBox", {
    Position = UDim2.fromOffset(12, 0),
    Size = UDim2.new(1, -24, 1, 0),
    BackgroundTransparency = 1,
    ClearTextOnFocus = false,
    ClipsDescendants = true,
    PlaceholderText = "WARPAH-xxxxxxxx-xxxxxxxx-xxxxxxxx-xxxxxxxx",
    PlaceholderColor3 = SUB,
    Text = "",
    TextColor3 = TEXT,
    TextXAlignment = Enum.TextXAlignment.Left,
    Font = Enum.Font.Code,
    TextSize = 13,
    ZIndex = 4,
    Parent = inputWrap,
  })
  box.Focused:Connect(function() tw(inputStroke, 0.2, { Color = PINK }) end)
  box.FocusLost:Connect(function() tw(inputStroke, 0.2, { Color = ITEM_HOVER }) end)

  local status = mk("TextLabel", {
    Position = UDim2.fromOffset(PAD, 126),
    Size = UDim2.new(1, -PAD * 2, 0, 26),
    BackgroundTransparency = 1,
    Text = firstMsg and tostring(firstMsg) or "",
    TextColor3 = RED,
    TextWrapped = true,
    TextXAlignment = Enum.TextXAlignment.Left,
    TextYAlignment = Enum.TextYAlignment.Center,
    Font = Enum.Font.GothamMedium,
    TextSize = 11,
    ZIndex = 3,
    Parent = inner,
  })

  local function setStatus(t, c)
    status.Text = t
    status.TextColor3 = c or SUB
  end

  local function button(text, pos, size, bg, fg, hover)
    local b = mk("TextButton", {
      Position = pos,
      Size = size,
      BackgroundColor3 = bg,
      AutoButtonColor = false,
      Text = text,
      TextColor3 = fg,
      Font = Enum.Font.GothamBold,
      TextSize = 13,
      ZIndex = 3,
      Parent = inner,
    })
    corner(b, 10)
    stroke(b, INK, 1.5, 0.3)
    b.MouseEnter:Connect(function() tw(b, 0.15, { BackgroundColor3 = hover }) end)
    b.MouseLeave:Connect(function() tw(b, 0.2, { BackgroundColor3 = bg }) end)
    return b
  end

  local redeemBtn = button("Redeem Key", UDim2.fromOffset(PAD, 156), UDim2.new(1, -PAD * 2, 0, 42),
    PINK, INK, PINK:Lerp(WHITE, 0.2))
  local getKeyBtn = button("Get Key", UDim2.fromOffset(PAD, 206), UDim2.new(0.5, -PAD - 5, 0, 38),
    ORANGE, INK, ORANGE:Lerp(WHITE, 0.2))
  local discordBtn = button("Join Discord", UDim2.new(0.5, 5, 0, 206), UDim2.new(0.5, -PAD - 5, 0, 38),
    ITEM, TEXT, ITEM_HOVER)

  mk("TextLabel", {
    Position = UDim2.fromOffset(PAD, 252),
    Size = UDim2.new(1, -PAD * 2, 0, 14),
    BackgroundTransparency = 1,
    Text = "Belum punya key? Tekan Get Key lalu tempel link di browser",
    TextColor3 = SUB,
    TextXAlignment = Enum.TextXAlignment.Center,
    TextTruncate = Enum.TextTruncate.AtEnd,
    Font = Enum.Font.Gotham,
    TextSize = 10,
    ZIndex = 3,
    Parent = inner,
  })

  local fxClock = os.clock()
  local fxConn = RS.RenderStepped:Connect(function(dt)
    local t = os.clock() - fxClock
    for _, g in ipairs(grads) do
      g.Rotation = (g.Rotation + dt * 60) % 360
    end
    local p = math.sin(t * 2.2) * 0.5 + 0.5
    glowInner.Transparency = 0.7 + p * 0.15
    glowOuter.Transparency = 0.86 + p * 0.08
    local s = (t % 3) / 1.4
    sweep.Position = UDim2.new(-0.3 + math.min(s, 1) * 1.6, 0, 0.5, 0)
  end)

  local function copy(text, label)
    local fn = setclipboard or toclipboard or (syn and syn.write_clipboard)
    if fn and pcall(fn, text) then
      setStatus(label .. " disalin, tempel di browser", GREEN)
    else
      setStatus(text, SUB)
    end
  end

  getKeyBtn.Activated:Connect(function() copy(FREE, "Link Get Key") end)
  discordBtn.Activated:Connect(function() copy(DISCORD, "Link Discord") end)

  local function explain(r)
    if not r then return "Gagal konek ke server. Coba lagi." end
    local s = r.status
    if s == "NOT_REDEEMED" then return "Key VIP belum di-redeem. Redeem dulu lewat tombol Redeem Key di Discord." end
    if s == "EXPIRED" then return "Key sudah expired. Ambil key baru lewat Get Key." end
    if s == "RATE_LIMIT" then return "Terlalu banyak percobaan. Tunggu beberapa detik." end
    if s == "HWID_MISMATCH" then return "Key terdaftar di perangkat lain. Reset lewat tombol Reset HWID di Discord." end
    return tostring(r.message or "Key tidak valid.")
  end

  local busy, result, resultKey, closed = false, nil, nil, false

  local function submit()
    if busy or result then return end
    local k = (box.Text or ""):gsub("%s+", "")
    if k == "" then
      setStatus("Masukkan key dulu.", RED)
      return
    end
    busy = true
    redeemBtn.Text = "Memeriksa..."
    setStatus("", SUB)
    task.spawn(function()
      local r = check(k)
      busy = false
      if r and r.success then
        redeemBtn.Text = "Berhasil"
        setStatus("Key valid! Memuat script...", GREEN)
        result, resultKey = r, k
      else
        redeemBtn.Text = "Redeem Key"
        setStatus(explain(r), RED)
      end
    end)
  end

  redeemBtn.Activated:Connect(submit)
  box.FocusLost:Connect(function(enter) if enter then submit() end end)
  closeBtn.Activated:Connect(function() closed = true end)

  while not result and not closed and screen.Parent do
    task.wait(0.1)
  end

  if result then task.wait(0.6) end
  fxConn:Disconnect()
  tw(scale, 0.25, { Scale = 0.9 })
  tw(inner, 0.25, { GroupTransparency = 1 })
  tw(card, 0.25, { BackgroundTransparency = 1 })
  tw(neon, 0.25, { Transparency = 1 })
  tw(glowInner, 0.25, { Transparency = 1 })
  tw(glowOuter, 0.25, { Transparency = 1 })
  tw(dim, 0.25, { BackgroundTransparency = 1 })
  task.wait(0.28)
  screen:Destroy()

  return result, resultKey
end

local function validateKey(k)
  local ok, resp = pcall(function()
    local payload = HttpService:JSONEncode({
      key = k,
      hwid = getHWID(),
      executor = getExecutorName(),
      place_id = tostring(game.PlaceId),
      user_id = tostring(lp.UserId)
    })
    return httpRequest(
      "https://www.warpahexplo.asia/api/validate",
      "POST",
      { ["Content-Type"] = "application/json" },
      payload
    )
  end)
  if not ok or not resp then return nil, "conn" end
  local okj, data = pcall(function() return HttpService:JSONDecode(resp) end)
  if not okj or type(data) ~= "table" then return nil, "json" end
  return data
end
local r
if key == "" then
  local KEY_FILE = "WarpahExp_Key.txt"
  local saved, firstMsg = "", nil
  pcall(function()
    if isfile and readfile and isfile(KEY_FILE) then saved = tostring(readfile(KEY_FILE)):gsub("%s+", "") end
  end)
  if saved ~= "" then
    local r0 = validateKey(saved)
    if r0 and r0.success then
      r, key = r0, saved
    elseif r0 and r0.status == "EXPIRED" then
      firstMsg = "Key tersimpan sudah expired. Masukkan key baru."
    elseif r0 then
      firstMsg = r0.message
    end
  end
  if not r then
    r, key = warpahKeyGui(validateKey, firstMsg)
    if not r then return end
  end
  pcall(function() if writefile then writefile(KEY_FILE, key) end end)
  if getgenv then getgenv().script_key = key end
else
  local err
  r, err = validateKey(key)
  if not r then
    if err == "json" then
      notif("Error", "Response server tidak valid.", {255,60,60}, 6)
    else
      notif("Connection Error", "Gagal konek ke server. Cek internet atau server sedang down.", {255,150,0}, 8)
    end
    return
  end
end
if r.status == "BANNED" then
  notif("Key Dibanned", r.message or "Key kamu telah dibanned. Hubungi admin di Discord.", {255,40,40}, 8)
  return
elseif r.status == "HWID_MISMATCH" then
  notif("HWID Mismatch", "Key terdaftar di perangkat lain. Minta reset HWID ke admin Discord.", {255,140,0}, 8)
  task.wait(2)
  pcall(function()
    game:GetService("TeleportService"):Teleport(game.PlaceId, lp)
  end)
  pcall(function()
    lp:Kick("[WarpahExploits] HWID Mismatch! Reset HWID lewat tombol Reset HWID di Discord WarpahExploits")
  end)
  return
elseif r.status == "EXPIRED" then
  notif("Key Expired", "Key kamu sudah kadaluarsa. Beli key baru di Discord WarpahExploits.", {255,140,0}, 8)
  return
elseif r.status == "RATE_LIMIT" then
  notif("Slow Down", "Terlalu banyak request. Tunggu beberapa detik lalu coba lagi.", {255,140,0}, 5)
  return
elseif not r.success then
  notif("Key Tidak Valid", r.message or "Key tidak terdaftar. Pastikan key kamu benar.", {255,40,40}, 8)
  return
end
notif("Authenticated", "Key valid! Memuat script... Execution #"..tostring(r.executions or 0), {0,200,80}, 4)
local _guiEnd = os.clock() + 4.5
getgenv()._warpah_token = r.token or ""
getgenv()._warpah_server = "https://www.warpahexplo.asia"
getgenv()._warpah_key = r.key or key
task.wait(0.3)
local _base = (type(r.script) == "string" and r.script ~= "") and ("https://www.warpahexplo.asia" .. r.script) or "https://www.warpahexplo.asia/api/scripts/e58682949c1b_NEW_FREESCRIPT_GUI-obfuscated.lua"
if _base == "" then
  notif("Error", "Script untuk key ini belum tersedia. Hubungi admin.", {255,60,60}, 8)
  return
end
local _tkn = getgenv()._warpah_token or ""
local _key = getgenv()._warpah_key or ""
local _scriptUrl = _base .. "?t=" .. _tkn
local sOk, sErr = pcall(function()
  local code
  if request then
    local res = request({ Url = _scriptUrl, Method = "GET", Headers = { ["x-script-token"] = _tkn } })
    code = res and res.Body
  elseif http and http.request then
    local res = http.request({ Url = _scriptUrl, Method = "GET", Headers = { ["x-script-token"] = _tkn } })
    code = res and res.Body
  elseif syn and syn.request then
    local res = syn.request({ Url = _scriptUrl, Method = "GET", Headers = { ["x-script-token"] = _tkn } })
    code = res and res.Body
  else
    code = game:HttpGet(_scriptUrl, true)
  end
  if not code or #code < 10 then
    error("Script eror")
  end
  local _left = (_guiEnd or 0) - os.clock()
  if _left > 0 then task.wait(_left) end
  loadstring(code)()
end)
if not sOk then
  notif("Script Error", "Gagal load script: "..tostring(sErr), {255,60,60}, 8)
end
