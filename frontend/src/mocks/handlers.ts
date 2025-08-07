/**
 * MSW (Mock Service Worker) request handlers
 */

import { rest } from 'msw';
import { v4 as uuidv4 } from 'uuid';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// Mock data store
const mockData = {
  users: new Map(),
  tokens: new Map(),
  bots: new Map(),
  trades: new Map(),
  strategies: new Map(),
  apiKeys: new Map(),
};

// Initialize with sample data
const sampleUser = {
  id: uuidv4(),
  email: 'demo@dipbot.io',
  username: 'demo_user',
  is_active: true,
  is_verified: true,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const sampleStrategy = {
  id: uuidv4(),
  name: 'Conservative Dip Buyer',
  description: 'Buys on 5% dips with tight stop loss',
  strategy_type: 'dip_buying',
  config: {
    dip_threshold: -5.0,
    recovery_target: 2.0,
    stop_loss: -3.0,
    take_profit: 5.0,
    time_window: '1h',
    indicators: [
      { name: 'RSI', params: { period: 14, oversold: 30 } },
      { name: 'MACD', params: { fast: 12, slow: 26, signal: 9 } },
    ],
  },
  is_active: true,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const sampleBot = {
  id: uuidv4(),
  name: 'BTC Dip Buyer',
  symbol: 'BTCUSDT',
  status: 'running',
  strategy_id: sampleStrategy.id,
  api_key_id: uuidv4(),
  is_paper_trading: true,
  max_position_size: 1000,
  current_position: 0.025,
  total_trades: 42,
  successful_trades: 28,
  total_profit_loss: 234.56,
  last_trade_at: new Date(Date.now() - 3600000).toISOString(),
  created_at: new Date(Date.now() - 86400000 * 7).toISOString(),
  updated_at: new Date().toISOString(),
  strategy: sampleStrategy,
};

// Store initial data
mockData.users.set(sampleUser.email, { ...sampleUser, password_hash: 'hashed_password' });
mockData.strategies.set(sampleStrategy.id, sampleStrategy);
mockData.bots.set(sampleBot.id, sampleBot);

// Helper functions
const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

const generateToken = () => {
  const token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.' + btoa(JSON.stringify({
    sub: sampleUser.id,
    email: sampleUser.email,
    exp: Date.now() + 3600000,
  })) + '.mock_signature';
  return token;
};

const verifyToken = (authHeader: string | null) => {
  if (!authHeader?.startsWith('Bearer ')) {
    return null;
  }
  const token = authHeader.substring(7);
  return mockData.tokens.get(token) || null;
};

// Request handlers
export const handlers = [
  // Auth endpoints
  rest.post(`${API_BASE}/auth/register`, async (req, res, ctx) => {
    await delay(300);
    const body = await req.json();
    
    if (mockData.users.has(body.email)) {
      return res(
        ctx.status(409),
        ctx.json({
          code: 'USER_EXISTS',
          message: 'User with this email already exists',
        })
      );
    }
    
    const newUser = {
      id: uuidv4(),
      email: body.email,
      username: body.username,
      is_active: true,
      is_verified: false,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    
    mockData.users.set(body.email, { ...newUser, password_hash: 'hashed' });
    
    return res(ctx.status(201), ctx.json(newUser));
  }),

  rest.post(`${API_BASE}/auth/login`, async (req, res, ctx) => {
    await delay(500);
    const body = await req.json();
    
    const user = mockData.users.get(body.email);
    if (!user || body.password !== 'SecurePass123!') {
      return res(
        ctx.status(401),
        ctx.json({
          code: 'INVALID_CREDENTIALS',
          message: 'Invalid email or password',
        })
      );
    }
    
    const accessToken = generateToken();
    const refreshToken = generateToken();
    
    mockData.tokens.set(accessToken, user);
    mockData.tokens.set(refreshToken, user);
    
    const { password_hash, ...userWithoutPassword } = user;
    
    return res(
      ctx.json({
        access_token: accessToken,
        refresh_token: refreshToken,
        token_type: 'bearer',
        expires_in: 3600,
        user: userWithoutPassword,
      })
    );
  }),

  rest.post(`${API_BASE}/auth/refresh`, async (req, res, ctx) => {
    await delay(200);
    const body = await req.json();
    
    const user = mockData.tokens.get(body.refresh_token);
    if (!user) {
      return res(
        ctx.status(401),
        ctx.json({
          code: 'INVALID_TOKEN',
          message: 'Invalid refresh token',
        })
      );
    }
    
    const newAccessToken = generateToken();
    mockData.tokens.set(newAccessToken, user);
    
    const { password_hash, ...userWithoutPassword } = user;
    
    return res(
      ctx.json({
        access_token: newAccessToken,
        refresh_token: body.refresh_token,
        token_type: 'bearer',
        expires_in: 3600,
        user: userWithoutPassword,
      })
    );
  }),

  rest.post(`${API_BASE}/auth/logout`, async (req, res, ctx) => {
    await delay(100);
    const token = req.headers.get('authorization')?.substring(7);
    if (token) {
      mockData.tokens.delete(token);
    }
    return res(ctx.json({ message: 'Logged out successfully' }));
  }),

  // User endpoints
  rest.get(`${API_BASE}/users/me`, async (req, res, ctx) => {
    await delay(200);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(
        ctx.status(401),
        ctx.json({
          code: 'UNAUTHORIZED',
          message: 'Authentication required',
        })
      );
    }
    
    const { password_hash, ...userWithoutPassword } = user;
    return res(ctx.json(userWithoutPassword));
  }),

  rest.patch(`${API_BASE}/users/me`, async (req, res, ctx) => {
    await delay(300);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const updates = await req.json();
    Object.assign(user, updates, { updated_at: new Date().toISOString() });
    
    const { password_hash, ...userWithoutPassword } = user;
    return res(ctx.json(userWithoutPassword));
  }),

  // Bot endpoints
  rest.get(`${API_BASE}/bots`, async (req, res, ctx) => {
    await delay(300);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const page = Number(req.url.searchParams.get('page') || 1);
    const limit = Number(req.url.searchParams.get('limit') || 20);
    const status = req.url.searchParams.get('status');
    
    let bots = Array.from(mockData.bots.values());
    
    if (status) {
      bots = bots.filter(bot => bot.status === status);
    }
    
    const total = bots.length;
    const pages = Math.ceil(total / limit);
    const start = (page - 1) * limit;
    const items = bots.slice(start, start + limit);
    
    return res(
      ctx.json({
        items,
        total,
        page,
        limit,
        pages,
      })
    );
  }),

  rest.post(`${API_BASE}/bots`, async (req, res, ctx) => {
    await delay(400);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const body = await req.json();
    const strategy = mockData.strategies.get(body.strategy_id);
    
    const newBot = {
      id: uuidv4(),
      ...body,
      status: 'inactive',
      current_position: 0,
      total_trades: 0,
      successful_trades: 0,
      total_profit_loss: 0,
      last_trade_at: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      strategy,
    };
    
    mockData.bots.set(newBot.id, newBot);
    
    return res(ctx.status(201), ctx.json(newBot));
  }),

  rest.get(`${API_BASE}/bots/:id`, async (req, res, ctx) => {
    await delay(200);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const bot = mockData.bots.get(req.params.id as string);
    
    if (!bot) {
      return res(
        ctx.status(404),
        ctx.json({
          code: 'NOT_FOUND',
          message: 'Bot not found',
        })
      );
    }
    
    return res(ctx.json(bot));
  }),

  rest.post(`${API_BASE}/bots/:id/control`, async (req, res, ctx) => {
    await delay(500);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const bot = mockData.bots.get(req.params.id as string);
    if (!bot) {
      return res(ctx.status(404));
    }
    
    const { action } = await req.json();
    
    const statusMap: Record<string, string> = {
      start: 'running',
      stop: 'inactive',
      pause: 'paused',
      resume: 'running',
    };
    
    bot.status = statusMap[action] || bot.status;
    bot.updated_at = new Date().toISOString();
    
    return res(ctx.json(bot));
  }),

  // Market endpoints
  rest.get(`${API_BASE}/market/ticker/:symbol`, async (req, res, ctx) => {
    await delay(100);
    
    const symbol = req.params.symbol as string;
    const basePrice = symbol === 'BTCUSDT' ? 45000 : 3000;
    const variation = Math.random() * 1000 - 500;
    
    return res(
      ctx.json({
        symbol,
        last_price: basePrice + variation,
        bid_price: basePrice + variation - 10,
        ask_price: basePrice + variation + 10,
        volume_24h: Math.random() * 1000000,
        price_change_24h: variation,
        price_change_percentage_24h: (variation / basePrice) * 100,
        high_24h: basePrice + 1000,
        low_24h: basePrice - 1000,
        timestamp: new Date().toISOString(),
      })
    );
  }),

  rest.get(`${API_BASE}/market/kline/:symbol`, async (req, res, ctx) => {
    await delay(200);
    
    const symbol = req.params.symbol as string;
    const interval = req.url.searchParams.get('interval') || '1h';
    const limit = Number(req.url.searchParams.get('limit') || 200);
    
    const klines = Array.from({ length: limit }, (_, i) => {
      const timestamp = new Date(Date.now() - i * 3600000).toISOString();
      const basePrice = 45000 - i * 10;
      
      return {
        timestamp,
        open: basePrice + Math.random() * 100,
        high: basePrice + Math.random() * 200,
        low: basePrice - Math.random() * 200,
        close: basePrice + Math.random() * 100 - 50,
        volume: Math.random() * 1000,
      };
    });
    
    return res(ctx.json(klines));
  }),

  rest.get(`${API_BASE}/market/analysis/:symbol`, async (req, res, ctx) => {
    await delay(600);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const symbol = req.params.symbol as string;
    
    return res(
      ctx.json({
        symbol,
        current_price: 45000 + Math.random() * 1000,
        analysis: {
          trend: ['bullish', 'bearish', 'neutral'][Math.floor(Math.random() * 3)],
          support_levels: [44000, 43500, 43000],
          resistance_levels: [46000, 46500, 47000],
          indicators: {
            rsi: 30 + Math.random() * 40,
            macd: {
              value: Math.random() * 100 - 50,
              signal: Math.random() * 100 - 50,
              histogram: Math.random() * 50 - 25,
            },
            moving_averages: {
              sma_20: 44800,
              sma_50: 44500,
              ema_20: 44900,
            },
          },
        },
        recommendation: ['strong_buy', 'buy', 'hold', 'sell', 'strong_sell'][Math.floor(Math.random() * 5)],
        confidence: 60 + Math.random() * 30,
      })
    );
  }),

  // Health endpoints
  rest.get(`${API_BASE}/health`, async (req, res, ctx) => {
    await delay(50);
    
    return res(
      ctx.json({
        status: 'healthy',
        timestamp: new Date().toISOString(),
        service: 'DipBot API',
        version: '1.0.0',
      })
    );
  }),

  rest.get(`${API_BASE}/health/detailed`, async (req, res, ctx) => {
    await delay(100);
    
    return res(
      ctx.json({
        status: 'healthy',
        timestamp: new Date().toISOString(),
        service: 'DipBot API',
        version: '1.0.0',
        uptime_seconds: 86400,
        uptime_human: '1d 0h 0m',
        checks: {
          database: {
            status: 'healthy',
            latency_ms: 2.5,
            database_size_mb: 124.3,
            active_connections: 5,
          },
          redis: {
            status: 'healthy',
            latency_ms: 0.8,
            connected_clients: 3,
            used_memory: '12.4MB',
          },
          bybit_api: {
            status: 'healthy',
            latency_ms: 45.2,
            time_sync_diff_seconds: 0.2,
          },
          system: {
            cpu_percent: 15.4,
            memory_percent: 42.1,
            disk_percent: 35.8,
          },
        },
      })
    );
  }),

  // Strategies endpoints
  rest.get(`${API_BASE}/strategies`, async (req, res, ctx) => {
    await delay(200);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const strategies = Array.from(mockData.strategies.values());
    return res(ctx.json(strategies));
  }),

  rest.post(`${API_BASE}/strategies`, async (req, res, ctx) => {
    await delay(300);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const body = await req.json();
    const newStrategy = {
      id: uuidv4(),
      ...body,
      is_active: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    
    mockData.strategies.set(newStrategy.id, newStrategy);
    
    return res(ctx.status(201), ctx.json(newStrategy));
  }),

  // Trades endpoints
  rest.get(`${API_BASE}/trades`, async (req, res, ctx) => {
    await delay(300);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const trades = Array.from({ length: 10 }, (_, i) => ({
      id: uuidv4(),
      bot_id: sampleBot.id,
      order_id: `ORDER_${Date.now()}_${i}`,
      symbol: 'BTCUSDT',
      trade_type: i % 2 === 0 ? 'buy' : 'sell',
      status: 'filled',
      entry_price: 44000 + Math.random() * 2000,
      exit_price: i % 2 === 1 ? 45000 + Math.random() * 1000 : null,
      quantity: 0.001 + Math.random() * 0.01,
      fees: Math.random() * 5,
      profit_loss: i % 2 === 1 ? Math.random() * 100 - 50 : null,
      profit_loss_percentage: i % 2 === 1 ? Math.random() * 10 - 5 : null,
      executed_at: new Date(Date.now() - i * 3600000).toISOString(),
      created_at: new Date(Date.now() - i * 3600000).toISOString(),
    }));
    
    return res(
      ctx.json({
        items: trades,
        total: trades.length,
        page: 1,
        limit: 20,
        pages: 1,
      })
    );
  }),

  // API Keys endpoints
  rest.get(`${API_BASE}/users/api-keys`, async (req, res, ctx) => {
    await delay(200);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const apiKeys = [
      {
        id: uuidv4(),
        name: 'Bybit Testnet',
        exchange: 'bybit',
        is_testnet: true,
        created_at: new Date(Date.now() - 86400000 * 30).toISOString(),
        last_used_at: new Date().toISOString(),
      },
      {
        id: uuidv4(),
        name: 'Bybit Main',
        exchange: 'bybit',
        is_testnet: false,
        created_at: new Date(Date.now() - 86400000 * 15).toISOString(),
        last_used_at: new Date(Date.now() - 3600000).toISOString(),
      },
    ];
    
    return res(ctx.json(apiKeys));
  }),

  rest.post(`${API_BASE}/users/api-keys`, async (req, res, ctx) => {
    await delay(400);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const body = await req.json();
    const newApiKey = {
      id: uuidv4(),
      name: body.name,
      exchange: body.exchange,
      is_testnet: body.is_testnet || false,
      created_at: new Date().toISOString(),
      last_used_at: null,
    };
    
    mockData.apiKeys.set(newApiKey.id, { ...newApiKey, api_key: body.api_key, api_secret: body.api_secret });
    
    return res(ctx.status(201), ctx.json(newApiKey));
  }),

  // Dip events endpoints
  rest.get(`${API_BASE}/market/dips`, async (req, res, ctx) => {
    await delay(300);
    const user = verifyToken(req.headers.get('authorization'));
    
    if (!user) {
      return res(ctx.status(401));
    }
    
    const dips = Array.from({ length: 5 }, (_, i) => ({
      id: uuidv4(),
      symbol: ['BTCUSDT', 'ETHUSDT'][i % 2],
      detected_at: new Date(Date.now() - i * 7200000).toISOString(),
      price_at_detection: 44000 - i * 500,
      dip_percentage: -5 - Math.random() * 5,
      recovery_price: i < 3 ? 45000 + Math.random() * 1000 : null,
      recovery_time: i < 3 ? new Date(Date.now() - i * 3600000).toISOString() : null,
      triggered_bots: Math.floor(Math.random() * 5),
      metadata: {
        rsi: 25 + Math.random() * 10,
        volume_spike: 1.5 + Math.random(),
      },
    }));
    
    return res(
      ctx.json({
        items: dips,
        total: dips.length,
        page: 1,
        limit: 20,
        pages: 1,
      })
    );
  }),
];

// WebSocket mock handler
export const wsHandler = {
  connect: (url: string) => {
    console.log('Mock WebSocket connected to:', url);
    
    // Simulate periodic events
    const intervals: NodeJS.Timeout[] = [];
    
    return {
      send: (data: string) => {
        const message = JSON.parse(data);
        console.log('Mock WebSocket received:', message);
        
        if (message.action === 'subscribe') {
          // Start sending mock data for subscribed channels
          message.channels.forEach((channel: string) => {
            if (channel.startsWith('ticker:')) {
              const interval = setInterval(() => {
                const event = {
                  event: 'ticker',
                  data: {
                    symbol: channel.split(':')[1],
                    last_price: 45000 + Math.random() * 1000,
                    bid_price: 44950,
                    ask_price: 45050,
                    volume_24h: Math.random() * 1000000,
                    price_change_24h: Math.random() * 1000 - 500,
                    price_change_percentage_24h: Math.random() * 10 - 5,
                    high_24h: 46000,
                    low_24h: 44000,
                    timestamp: new Date().toISOString(),
                  },
                  timestamp: new Date().toISOString(),
                };
                // In real implementation, this would be sent to the client
                console.log('Mock WebSocket event:', event);
              }, 2000);
              intervals.push(interval);
            }
          });
        }
      },
      close: () => {
        console.log('Mock WebSocket closed');
        intervals.forEach(clearInterval);
      },
    };
  },
};