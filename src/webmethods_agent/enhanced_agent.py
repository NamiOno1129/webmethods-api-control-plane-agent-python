"""
Enhanced webMethods API Control Plane Agent with Health Checks and Prometheus Metrics
"""

import asyncio
import logging
import os
import signal
import sys
from datetime import datetime, timezone
from aiohttp import web
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

# Import base agent components
from .agent import AgentConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Prometheus Metrics
heartbeat_counter = Counter('agent_heartbeats_sent_total', 'Total heartbeats sent to Control Plane')
heartbeat_failures = Counter('agent_heartbeat_failures_total', 'Total heartbeat failures')
runtime_status = Gauge('agent_runtime_status', 'Runtime status (1=UP, 0=DOWN)')
control_plane_connectivity = Gauge('agent_control_plane_connected', 'Control Plane connectivity (1=connected, 0=disconnected)')

class HealthCheckServer:
    """HTTP server for health checks and metrics"""
    
    def __init__(self, port: int = 8080):
        self.port = port
        self.app = web.Application()
        self.runner = None
        self.site = None
        self.agent_status = {
            'healthy': True,
            'ready': False,
            'last_heartbeat': None,
            'errors': []
        }
        
        # Setup routes
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/ready', self.readiness_check)
        self.app.router.add_get('/metrics', self.metrics_endpoint)
        self.app.router.add_get('/status', self.status_endpoint)
    
    async def start(self):
        """Start the health check server"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
        await self.site.start()
        logger.info(f"Health check server started on port {self.port}")
    
    async def stop(self):
        """Stop the health check server"""
        if self.site:
            await self.site.stop()
        if self.runner:
            await self.runner.cleanup()
    
    async def health_check(self, request):
        """Liveness probe endpoint"""
        if self.agent_status['healthy']:
            return web.json_response({'status': 'healthy'}, status=200)
        else:
            return web.json_response({'status': 'unhealthy'}, status=503)
    
    async def readiness_check(self, request):
        """Readiness probe endpoint"""
        if self.agent_status['ready']:
            return web.json_response({'status': 'ready'}, status=200)
        else:
            return web.json_response({'status': 'not ready'}, status=503)
    
    async def metrics_endpoint(self, request):
        """Prometheus metrics endpoint"""
        metrics_data = generate_latest()
        return web.Response(text=metrics_data.decode('utf-8'), content_type=CONTENT_TYPE_LATEST)
    
    async def status_endpoint(self, request):
        """Detailed status endpoint"""
        return web.json_response(self.agent_status)

class EnhancedWebMethodsAgent:
    """Enhanced WebMethods Agent with health checks and metrics"""
    
    def __init__(self, config: AgentConfig, health_check_port: int = 8080):
        self.config = config
        self.health_server = HealthCheckServer(health_check_port)
        self.running = False
        self.shutdown_event = asyncio.Event()
    
    async def start(self):
        """Start the enhanced agent with health checks"""
        logger.info("Starting Enhanced webMethods API Control Plane Agent")
        
        try:
            # Start health check server
            await self.health_server.start()
            self.health_server.agent_status['healthy'] = True
            self.health_server.agent_status['ready'] = True
            
            # Set initial metrics
            control_plane_connectivity.set(1)
            runtime_status.set(1)
            
            # Start background monitoring
            self.running = True
            
            tasks = [
                asyncio.create_task(self._heartbeat_simulation()),
                asyncio.create_task(self._wait_for_shutdown())
            ]
            
            logger.info("Agent started successfully. Health endpoints available at:")
            logger.info(f"  Health: http://localhost:{self.health_server.port}/health")
            logger.info(f"  Metrics: http://localhost:{self.health_server.port}/metrics")
            logger.info(f"  Status: http://localhost:{self.health_server.port}/status")
            
            # Wait for shutdown signal
            await asyncio.gather(*tasks, return_exceptions=True)
            
        except Exception as e:
            logger.error(f"Failed to start agent: {e}")
            self.health_server.agent_status['healthy'] = False
            control_plane_connectivity.set(0)
            raise
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("Initiating graceful shutdown...")
        self.running = False
        self.shutdown_event.set()
        
        # Update health status
        self.health_server.agent_status['healthy'] = False
        self.health_server.agent_status['ready'] = False
        
        # Stop health server
        await self.health_server.stop()
        
        logger.info("Shutdown complete")
    
    async def _wait_for_shutdown(self):
        """Wait for shutdown signal"""
        await self.shutdown_event.wait()
    
    async def _heartbeat_simulation(self):
        """Simulate heartbeat sending"""
        while self.running:
            try:
                # Simulate heartbeat
                heartbeat_counter.inc()
                self.health_server.agent_status['last_heartbeat'] = datetime.now(timezone.utc).isoformat()
                logger.info("Heartbeat sent (simulated)")
                
            except Exception as e:
                heartbeat_failures.inc()
                logger.error(f"Heartbeat failed: {e}")
            
            await asyncio.sleep(self.config.heartbeat_interval)

# Main execution
async def main():
    """Enhanced main function with comprehensive error handling"""
    
    try:
        # Load configuration
        config = AgentConfig.from_env()
        logger.info(f"Starting agent for runtime: {config.runtime_name}")
        
        # Get health check port
        health_port = int(os.getenv('HEALTH_CHECK_PORT', '8080'))
        
        # Create and start enhanced agent
        agent = EnhancedWebMethodsAgent(config, health_port)
        
        # Setup signal handlers
        def signal_handler(sig, frame):
            logger.info(f"Received signal {sig}, initiating shutdown...")
            asyncio.create_task(agent.shutdown())
        
        signal.signal(signal.SIGTERM, signal_handler)
        signal.signal(signal.SIGINT, signal_handler)
        
        # Start agent
        await agent.start()
        
    except KeyboardInterrupt:
        logger.info("Received interrupt signal, shutting down...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Set event loop policy for better performance
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Agent stopped by user")
    except Exception as e:
        logger.error(f"Agent failed: {e}")
        sys.exit(1)
