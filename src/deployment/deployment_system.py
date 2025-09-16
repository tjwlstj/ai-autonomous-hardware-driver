#!/usr/bin/env python3
"""
AI 생성 드라이버를 위한 점진적 배포 및 실시간 모니터링 시스템
문서의 4.5.3 점진적 배포 전략을 구현
"""

import json
import time
import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import statistics
import threading
import queue
import sqlite3
from contextlib import contextmanager

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DeploymentStage(Enum):
    """배포 단계"""
    CANARY = "canary"
    SMALL_SCALE = "small_scale"
    MEDIUM_SCALE = "medium_scale"
    FULL_SCALE = "full_scale"
    ROLLBACK = "rollback"

class SystemHealth(Enum):
    """시스템 건강 상태"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class DeploymentTarget:
    """배포 대상 정보"""
    id: str
    name: str
    environment: str  # dev, staging, production
    capacity: int
    current_load: int = 0
    health_status: SystemHealth = SystemHealth.UNKNOWN
    last_update: datetime = field(default_factory=datetime.now)

@dataclass
class PerformanceMetrics:
    """성능 메트릭"""
    timestamp: datetime
    target_id: str
    cpu_usage: float
    memory_usage: float
    disk_io_rate: float
    network_io_rate: float
    error_rate: float
    response_time_ms: float
    throughput_ops_sec: float
    active_connections: int

@dataclass
class DeploymentConfig:
    """배포 설정"""
    driver_name: str
    version: str
    rollout_strategy: str  # canary, blue_green, rolling
    canary_percentage: int = 1
    small_scale_percentage: int = 5
    medium_scale_percentage: int = 25
    health_check_interval_sec: int = 30
    rollback_threshold_error_rate: float = 0.05
    rollback_threshold_response_time_ms: float = 1000
    auto_rollback_enabled: bool = True

class MetricsCollector:
    """메트릭 수집기"""
    
    def __init__(self, collection_interval: int = 30):
        self.collection_interval = collection_interval
        self.metrics_queue = queue.Queue()
        self.active_targets = {}
        self.collection_thread = None
        self.stop_event = threading.Event()
    
    def start_collection(self):
        """메트릭 수집 시작"""
        if self.collection_thread is None or not self.collection_thread.is_alive():
            self.stop_event.clear()
            self.collection_thread = threading.Thread(target=self._collection_loop)
            self.collection_thread.start()
            logger.info("메트릭 수집 시작됨")
    
    def stop_collection(self):
        """메트릭 수집 중지"""
        self.stop_event.set()
        if self.collection_thread:
            self.collection_thread.join()
        logger.info("메트릭 수집 중지됨")
    
    def add_target(self, target: DeploymentTarget):
        """모니터링 대상 추가"""
        self.active_targets[target.id] = target
        logger.info(f"모니터링 대상 추가: {target.name}")
    
    def remove_target(self, target_id: str):
        """모니터링 대상 제거"""
        if target_id in self.active_targets:
            del self.active_targets[target_id]
            logger.info(f"모니터링 대상 제거: {target_id}")
    
    def _collection_loop(self):
        """메트릭 수집 루프"""
        while not self.stop_event.is_set():
            current_time = datetime.now()
            
            for target_id, target in self.active_targets.items():
                try:
                    metrics = self._collect_target_metrics(target)
                    self.metrics_queue.put(metrics)
                    
                    # 타겟 상태 업데이트
                    target.last_update = current_time
                    target.health_status = self._assess_health(metrics)
                    
                except Exception as e:
                    logger.error(f"메트릭 수집 실패 - {target.name}: {e}")
                    target.health_status = SystemHealth.UNKNOWN
            
            time.sleep(self.collection_interval)
    
    def _collect_target_metrics(self, target: DeploymentTarget) -> PerformanceMetrics:
        """개별 타겟의 메트릭 수집 (시뮬레이션)"""
        import random
        
        # 시스템 로드에 따른 기본 성능 시뮬레이션
        load_factor = target.current_load / max(target.capacity, 1)
        
        # CPU 사용률 (로드에 따라 증가)
        base_cpu = 10 + (load_factor * 60)
        cpu_usage = max(0, min(100, base_cpu + random.gauss(0, 5)))
        
        # 메모리 사용률
        base_memory = 20 + (load_factor * 50)
        memory_usage = max(0, min(100, base_memory + random.gauss(0, 3)))
        
        # 응답시간 (로드가 높을수록 증가)
        base_response_time = 50 + (load_factor * 200)
        response_time = max(0, base_response_time + random.gauss(0, 20))
        
        # 처리량 (로드가 높으면 감소)
        max_throughput = 1000
        throughput = max_throughput * (1 - load_factor * 0.7) + random.gauss(0, 50)
        
        # 오류율 (로드가 높을수록 증가)
        base_error_rate = load_factor * 0.02
        error_rate = max(0, base_error_rate + random.gauss(0, 0.005))
        
        return PerformanceMetrics(
            timestamp=datetime.now(),
            target_id=target.id,
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            disk_io_rate=random.uniform(10, 100),
            network_io_rate=random.uniform(50, 500),
            error_rate=error_rate,
            response_time_ms=response_time,
            throughput_ops_sec=max(0, throughput),
            active_connections=target.current_load
        )
    
    def _assess_health(self, metrics: PerformanceMetrics) -> SystemHealth:
        """메트릭 기반 건강 상태 평가"""
        critical_conditions = [
            metrics.cpu_usage > 90,
            metrics.memory_usage > 90,
            metrics.error_rate > 0.1,  # 10% 이상 오류율
            metrics.response_time_ms > 2000  # 2초 이상 응답시간
        ]
        
        warning_conditions = [
            metrics.cpu_usage > 70,
            metrics.memory_usage > 70,
            metrics.error_rate > 0.05,  # 5% 이상 오류율
            metrics.response_time_ms > 1000  # 1초 이상 응답시간
        ]
        
        if any(critical_conditions):
            return SystemHealth.CRITICAL
        elif any(warning_conditions):
            return SystemHealth.WARNING
        else:
            return SystemHealth.HEALTHY

class HealthMonitor:
    """건강 상태 모니터"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.health_history = {}
        self.alert_thresholds = {
            SystemHealth.CRITICAL: 1,  # 즉시 알림
            SystemHealth.WARNING: 3,   # 3회 연속 시 알림
            SystemHealth.UNKNOWN: 5    # 5회 연속 시 알림
        }
        self.consecutive_alerts = {}
    
    def check_system_health(self) -> Dict[str, SystemHealth]:
        """전체 시스템 건강 상태 확인"""
        current_health = {}
        
        for target_id, target in self.metrics_collector.active_targets.items():
            current_health[target_id] = target.health_status
            
            # 연속 알림 카운터 업데이트
            if target_id not in self.consecutive_alerts:
                self.consecutive_alerts[target_id] = {}
            
            if target.health_status in [SystemHealth.CRITICAL, SystemHealth.WARNING, SystemHealth.UNKNOWN]:
                status = target.health_status
                self.consecutive_alerts[target_id][status] = self.consecutive_alerts[target_id].get(status, 0) + 1
                
                # 알림 임계값 확인
                if self.consecutive_alerts[target_id][status] >= self.alert_thresholds[status]:
                    self._trigger_alert(target, status)
                    self.consecutive_alerts[target_id][status] = 0  # 카운터 리셋
            else:
                # 건강한 상태면 카운터 리셋
                self.consecutive_alerts[target_id] = {}
        
        return current_health
    
    def _trigger_alert(self, target: DeploymentTarget, health_status: SystemHealth):
        """알림 발생"""
        logger.warning(f"건강 상태 알림 - {target.name}: {health_status.value}")
        
        # 실제 구현에서는 이메일, Slack, PagerDuty 등으로 알림 전송
        alert_message = {
            "timestamp": datetime.now().isoformat(),
            "target_id": target.id,
            "target_name": target.name,
            "health_status": health_status.value,
            "environment": target.environment
        }
        
        # 알림 로그 저장 (실제로는 외부 시스템으로 전송)
        logger.info(f"알림 전송: {json.dumps(alert_message, indent=2)}")

class GradualDeploymentManager:
    """점진적 배포 관리자"""
    
    def __init__(self, config: DeploymentConfig, metrics_collector: MetricsCollector, health_monitor: HealthMonitor):
        self.config = config
        self.metrics_collector = metrics_collector
        self.health_monitor = health_monitor
        self.current_stage = None
        self.deployment_start_time = None
        self.stage_start_time = None
        self.deployment_targets = []
        self.rollback_triggered = False
    
    def start_deployment(self, targets: List[DeploymentTarget]) -> bool:
        """배포 시작"""
        logger.info(f"점진적 배포 시작: {self.config.driver_name} v{self.config.version}")
        
        self.deployment_targets = targets
        self.deployment_start_time = datetime.now()
        self.rollback_triggered = False
        
        # 카나리 배포부터 시작
        return self._advance_to_stage(DeploymentStage.CANARY)
    
    def _advance_to_stage(self, stage: DeploymentStage) -> bool:
        """다음 단계로 진행"""
        logger.info(f"배포 단계 진행: {stage.value}")
        
        self.current_stage = stage
        self.stage_start_time = datetime.now()
        
        # 단계별 배포 비율 결정
        deployment_percentage = self._get_deployment_percentage(stage)
        
        # 배포 대상 선택 및 배포 실행
        selected_targets = self._select_targets_for_stage(deployment_percentage)
        
        if not selected_targets:
            logger.error(f"배포 대상이 없습니다: {stage.value}")
            return False
        
        # 실제 배포 실행 (시뮬레이션)
        success = self._execute_deployment(selected_targets)
        
        if success:
            logger.info(f"단계 {stage.value} 배포 완료: {len(selected_targets)}개 대상")
            
            # 건강 상태 모니터링 시작
            self._start_stage_monitoring()
            return True
        else:
            logger.error(f"단계 {stage.value} 배포 실패")
            return False
    
    def _get_deployment_percentage(self, stage: DeploymentStage) -> int:
        """단계별 배포 비율 반환"""
        percentage_map = {
            DeploymentStage.CANARY: self.config.canary_percentage,
            DeploymentStage.SMALL_SCALE: self.config.small_scale_percentage,
            DeploymentStage.MEDIUM_SCALE: self.config.medium_scale_percentage,
            DeploymentStage.FULL_SCALE: 100
        }
        return percentage_map.get(stage, 0)
    
    def _select_targets_for_stage(self, percentage: int) -> List[DeploymentTarget]:
        """단계별 배포 대상 선택"""
        total_targets = len(self.deployment_targets)
        target_count = max(1, int(total_targets * percentage / 100))
        
        # 환경별 우선순위 (dev -> staging -> production)
        sorted_targets = sorted(
            self.deployment_targets,
            key=lambda t: (t.environment == 'production', t.environment == 'staging', t.current_load)
        )
        
        return sorted_targets[:target_count]
    
    def _execute_deployment(self, targets: List[DeploymentTarget]) -> bool:
        """실제 배포 실행 (시뮬레이션)"""
        success_count = 0
        
        for target in targets:
            try:
                # 배포 시뮬레이션 (실제로는 드라이버 설치/업데이트)
                logger.info(f"배포 실행 중: {target.name}")
                
                # 시뮬레이션된 배포 성공률 (95%)
                import random
                if random.random() > 0.05:
                    success_count += 1
                    target.current_load = min(target.capacity, target.current_load + 10)
                    logger.info(f"배포 성공: {target.name}")
                else:
                    logger.error(f"배포 실패: {target.name}")
                
                time.sleep(0.1)  # 배포 시간 시뮬레이션
                
            except Exception as e:
                logger.error(f"배포 오류 - {target.name}: {e}")
        
        # 80% 이상 성공하면 단계 성공으로 간주
        success_rate = success_count / len(targets)
        return success_rate >= 0.8
    
    def _start_stage_monitoring(self):
        """단계별 모니터링 시작"""
        # 별도 스레드에서 모니터링 실행
        monitoring_thread = threading.Thread(target=self._monitor_stage_health)
        monitoring_thread.start()
    
    def _monitor_stage_health(self):
        """단계별 건강 상태 모니터링"""
        monitoring_duration = 300  # 5분간 모니터링
        check_interval = self.config.health_check_interval_sec
        
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            if self.rollback_triggered:
                break
            
            # 건강 상태 확인
            health_status = self.health_monitor.check_system_health()
            
            # 롤백 조건 확인
            if self._should_rollback(health_status):
                self._trigger_rollback()
                break
            
            time.sleep(check_interval)
        
        # 모니터링 완료 후 다음 단계로 진행 (롤백되지 않은 경우)
        if not self.rollback_triggered:
            self._proceed_to_next_stage()
    
    def _should_rollback(self, health_status: Dict[str, SystemHealth]) -> bool:
        """롤백 조건 확인"""
        if not self.config.auto_rollback_enabled:
            return False
        
        critical_count = sum(1 for status in health_status.values() if status == SystemHealth.CRITICAL)
        total_targets = len(health_status)
        
        # 30% 이상의 대상이 Critical 상태면 롤백
        if total_targets > 0 and critical_count / total_targets >= 0.3:
            logger.warning(f"롤백 조건 충족: {critical_count}/{total_targets} 대상이 Critical 상태")
            return True
        
        # 추가 롤백 조건들 (메트릭 기반)
        recent_metrics = self._get_recent_metrics()
        if recent_metrics:
            avg_error_rate = statistics.mean([m.error_rate for m in recent_metrics])
            avg_response_time = statistics.mean([m.response_time_ms for m in recent_metrics])
            
            if (avg_error_rate > self.config.rollback_threshold_error_rate or
                avg_response_time > self.config.rollback_threshold_response_time_ms):
                logger.warning(f"성능 임계값 초과 - 오류율: {avg_error_rate:.3f}, 응답시간: {avg_response_time:.1f}ms")
                return True
        
        return False
    
    def _get_recent_metrics(self) -> List[PerformanceMetrics]:
        """최근 메트릭 조회"""
        recent_metrics = []
        
        # 큐에서 최근 메트릭 수집
        try:
            while not self.metrics_collector.metrics_queue.empty():
                metrics = self.metrics_collector.metrics_queue.get_nowait()
                
                # 최근 5분 이내의 메트릭만 사용
                if datetime.now() - metrics.timestamp < timedelta(minutes=5):
                    recent_metrics.append(metrics)
        except queue.Empty:
            pass
        
        return recent_metrics
    
    def _trigger_rollback(self):
        """롤백 실행"""
        logger.error("자동 롤백 실행!")
        
        self.rollback_triggered = True
        self.current_stage = DeploymentStage.ROLLBACK
        
        # 롤백 실행 (시뮬레이션)
        for target in self.deployment_targets:
            try:
                logger.info(f"롤백 실행: {target.name}")
                # 실제로는 이전 버전으로 복원
                target.current_load = max(0, target.current_load - 10)
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"롤백 오류 - {target.name}: {e}")
        
        logger.info("롤백 완료")
    
    def _proceed_to_next_stage(self):
        """다음 단계로 진행"""
        next_stage_map = {
            DeploymentStage.CANARY: DeploymentStage.SMALL_SCALE,
            DeploymentStage.SMALL_SCALE: DeploymentStage.MEDIUM_SCALE,
            DeploymentStage.MEDIUM_SCALE: DeploymentStage.FULL_SCALE,
            DeploymentStage.FULL_SCALE: None  # 배포 완료
        }
        
        next_stage = next_stage_map.get(self.current_stage)
        
        if next_stage:
            logger.info(f"다음 단계로 진행: {next_stage.value}")
            self._advance_to_stage(next_stage)
        else:
            logger.info("점진적 배포 완료!")
            self._finalize_deployment()
    
    def _finalize_deployment(self):
        """배포 완료 처리"""
        total_time = datetime.now() - self.deployment_start_time
        logger.info(f"배포 완료 - 총 소요시간: {total_time}")
        
        # 배포 결과 리포트 생성
        deployment_report = {
            "driver_name": self.config.driver_name,
            "version": self.config.version,
            "start_time": self.deployment_start_time.isoformat(),
            "total_duration": str(total_time),
            "final_stage": self.current_stage.value if self.current_stage else "completed",
            "rollback_triggered": self.rollback_triggered,
            "target_count": len(self.deployment_targets)
        }
        
        logger.info(f"배포 리포트: {json.dumps(deployment_report, indent=2)}")

class DeploymentDatabase:
    """배포 이력 데이터베이스"""
    
    def __init__(self, db_path: str = "deployment_history.db"):
        self.db_path = db_path
        self._init_database()
    
    def _init_database(self):
        """데이터베이스 초기화"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS deployments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    driver_name TEXT NOT NULL,
                    version TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    start_time DATETIME,
                    end_time DATETIME,
                    status TEXT,
                    target_count INTEGER,
                    rollback_triggered BOOLEAN,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metrics_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    target_id TEXT NOT NULL,
                    timestamp DATETIME,
                    cpu_usage REAL,
                    memory_usage REAL,
                    error_rate REAL,
                    response_time_ms REAL,
                    throughput_ops_sec REAL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def save_deployment_record(self, deployment_info: Dict[str, Any]):
        """배포 기록 저장"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO deployments 
                (driver_name, version, stage, start_time, end_time, status, target_count, rollback_triggered)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                deployment_info.get('driver_name'),
                deployment_info.get('version'),
                deployment_info.get('stage'),
                deployment_info.get('start_time'),
                deployment_info.get('end_time'),
                deployment_info.get('status'),
                deployment_info.get('target_count'),
                deployment_info.get('rollback_triggered', False)
            ))
            
            conn.commit()
    
    def save_metrics(self, metrics: PerformanceMetrics):
        """메트릭 저장"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO metrics_history 
                (target_id, timestamp, cpu_usage, memory_usage, error_rate, response_time_ms, throughput_ops_sec)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                metrics.target_id,
                metrics.timestamp.isoformat(),
                metrics.cpu_usage,
                metrics.memory_usage,
                metrics.error_rate,
                metrics.response_time_ms,
                metrics.throughput_ops_sec
            ))
            
            conn.commit()

def main():
    """메인 실행 함수"""
    # 배포 설정
    config = DeploymentConfig(
        driver_name="AI_Generated_UART_Driver",
        version="1.0.0",
        rollout_strategy="canary",
        canary_percentage=5,
        small_scale_percentage=15,
        medium_scale_percentage=50,
        health_check_interval_sec=10,
        auto_rollback_enabled=True
    )
    
    # 배포 대상 생성
    targets = [
        DeploymentTarget("dev-01", "Development Server 1", "dev", 100),
        DeploymentTarget("dev-02", "Development Server 2", "dev", 100),
        DeploymentTarget("staging-01", "Staging Server 1", "staging", 200),
        DeploymentTarget("staging-02", "Staging Server 2", "staging", 200),
        DeploymentTarget("prod-01", "Production Server 1", "production", 500),
        DeploymentTarget("prod-02", "Production Server 2", "production", 500),
        DeploymentTarget("prod-03", "Production Server 3", "production", 500),
        DeploymentTarget("prod-04", "Production Server 4", "production", 500),
    ]
    
    # 시스템 구성 요소 초기화
    metrics_collector = MetricsCollector(collection_interval=5)
    health_monitor = HealthMonitor(metrics_collector)
    deployment_manager = GradualDeploymentManager(config, metrics_collector, health_monitor)
    deployment_db = DeploymentDatabase()
    
    # 모니터링 대상 추가
    for target in targets:
        metrics_collector.add_target(target)
    
    # 메트릭 수집 시작
    metrics_collector.start_collection()
    
    try:
        # 점진적 배포 시작
        logger.info("점진적 배포 시스템 데모 시작")
        deployment_success = deployment_manager.start_deployment(targets)
        
        if deployment_success:
            # 배포 진행 상황 모니터링 (데모용으로 30초간)
            logger.info("배포 진행 상황 모니터링 중...")
            time.sleep(30)
        else:
            logger.error("배포 시작 실패")
    
    except KeyboardInterrupt:
        logger.info("사용자에 의해 중단됨")
    
    finally:
        # 메트릭 수집 중지
        metrics_collector.stop_collection()
        logger.info("점진적 배포 시스템 데모 종료")

if __name__ == "__main__":
    main()

