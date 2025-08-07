#!/usr/bin/env node

/**
 * Generate TypeScript types from OpenAPI specification
 */

const { exec } = require('child_process');
const { promisify } = require('util');
const fs = require('fs').promises;
const path = require('path');

const execAsync = promisify(exec);

async function generateTypes() {
  const openApiPath = path.join(__dirname, '..', 'openapi.yaml');
  const outputPath = path.join(__dirname, '..', '..', 'frontend', 'src', 'types', 'api.ts');
  
  console.log('📝 Generating TypeScript types from OpenAPI specification...');
  
  try {
    // Check if openapi-typescript is installed
    try {
      await execAsync('npx openapi-typescript --version');
    } catch {
      console.log('📦 Installing openapi-typescript...');
      await execAsync('npm install -D openapi-typescript');
    }
    
    // Generate types
    const command = `npx openapi-typescript ${openApiPath} -o ${outputPath}`;
    console.log(`Running: ${command}`);
    
    const { stdout, stderr } = await execAsync(command);
    
    if (stderr) {
      console.error('⚠️ Warnings:', stderr);
    }
    
    // Add custom type exports and utilities
    const additionalTypes = `
// Custom type utilities
export type AsyncResponse<T> = Promise<{ data: T; error?: never } | { data?: never; error: Error }>;

// Extract specific types from paths
export type LoginRequest = paths['/auth/login']['post']['requestBody']['content']['application/json'];
export type LoginResponse = paths['/auth/login']['post']['responses']['200']['content']['application/json'];
export type RegisterRequest = paths['/auth/register']['post']['requestBody']['content']['application/json'];

export type User = components['schemas']['User'];
export type Bot = components['schemas']['Bot'];
export type BotCreate = components['schemas']['BotCreate'];
export type BotUpdate = components['schemas']['BotUpdate'];
export type BotStatus = components['schemas']['BotStatus'];
export type BotControl = components['schemas']['BotControl'];

export type Trade = components['schemas']['Trade'];
export type TradeType = components['schemas']['TradeType'];
export type TradeStatus = components['schemas']['TradeStatus'];

export type BotStrategy = components['schemas']['BotStrategy'];
export type StrategyCreate = components['schemas']['StrategyCreate'];

export type APIKey = components['schemas']['APIKey'];
export type APIKeyCreate = components['schemas']['APIKeyCreate'];

export type MarketTicker = components['schemas']['MarketTicker'];
export type Kline = components['schemas']['Kline'];
export type MarketAnalysis = components['schemas']['MarketAnalysis'];

export type DipEvent = components['schemas']['DipEvent'];

export type HealthCheck = components['schemas']['HealthCheck'];
export type DetailedHealthCheck = components['schemas']['DetailedHealthCheck'];
export type HealthStatus = components['schemas']['HealthStatus'];

export type WebSocketEvent = components['schemas']['WebSocketEvent'];
export type WebSocketSubscription = components['schemas']['WebSocketSubscription'];

export type PaginatedResponse<T> = {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
};

export type ApiError = {
  code: string;
  message: string;
  details?: Record<string, any>;
};

export type ValidationError = {
  detail: Array<{
    loc: string[];
    msg: string;
    type: string;
  }>;
};

// WebSocket event types
export type WSTickerEvent = {
  event: 'ticker';
  data: MarketTicker;
  timestamp: string;
};

export type WSTradeEvent = {
  event: 'trade_executed';
  data: Trade;
  timestamp: string;
};

export type WSBotStatusEvent = {
  event: 'bot_status_changed';
  data: {
    bot_id: string;
    old_status: BotStatus;
    new_status: BotStatus;
    timestamp: string;
  };
};

export type WSDipEvent = {
  event: 'dip_detected';
  data: DipEvent;
  timestamp: string;
};

export type WSPositionEvent = {
  event: 'position_update';
  data: {
    bot_id: string;
    symbol: string;
    position_size: number;
    average_price: number;
    unrealized_pnl: number;
    timestamp: string;
  };
};

export type WSEvent = 
  | WSTickerEvent
  | WSTradeEvent
  | WSBotStatusEvent
  | WSDipEvent
  | WSPositionEvent;
`;
    
    // Append additional types
    const currentContent = await fs.readFile(outputPath, 'utf8');
    await fs.writeFile(outputPath, currentContent + additionalTypes);
    
    console.log('✅ TypeScript types generated successfully!');
    console.log(`📁 Output: ${outputPath}`);
    
  } catch (error) {
    console.error('❌ Error generating types:', error);
    process.exit(1);
  }
}

// Run if called directly
if (require.main === module) {
  generateTypes();
}

module.exports = { generateTypes };