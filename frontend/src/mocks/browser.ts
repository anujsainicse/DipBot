/**
 * MSW Browser worker setup
 */

import { setupWorker } from 'msw';
import { handlers } from './handlers';

// This configures a Service Worker with the given request handlers
export const worker = setupWorker(...handlers);

// Start options
export const workerOptions = {
  onUnhandledRequest: 'bypass' as const,
  serviceWorker: {
    url: '/mockServiceWorker.js',
    options: {
      scope: '/',
    },
  },
};

// Helper to start the worker with proper environment checks
export async function startMockServiceWorker() {
  if (process.env.NODE_ENV === 'development' && process.env.REACT_APP_USE_MOCKS === 'true') {
    try {
      await worker.start(workerOptions);
      console.log('🔧 Mock Service Worker started');
      
      // Log intercepted requests in development
      if (process.env.NODE_ENV === 'development') {
        worker.events.on('request:start', ({ request }) => {
          console.log('MSW intercepted:', request.method, request.url);
        });
        
        worker.events.on('response:mocked', ({ request, response }) => {
          console.log(
            'MSW responded:',
            request.method,
            request.url,
            'with status',
            response.status
          );
        });
      }
    } catch (error) {
      console.error('Failed to start Mock Service Worker:', error);
    }
  }
}

// Export for testing environments
export { handlers };