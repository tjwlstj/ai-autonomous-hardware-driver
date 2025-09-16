#!/usr/bin/env python3
"""
AI 기반 자율 하드웨어 드라이버 개발 시스템
메인 실행 스크립트
"""

import os
import sys
import argparse
import logging
from typing import Dict, Any

# 프로젝트 모듈 임포트
from src.core import DriverGenerator, OpenAICodeGenerator, HardwareSpec, DriverRequirement
from src.verification import ComprehensiveVerificationSystem
from src.deployment import (
    GradualDeploymentManager, MetricsCollector, HealthMonitor, 
    DeploymentConfig, DeploymentTarget
)

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_sample_hardware_spec() -> HardwareSpec:
    """샘플 하드웨어 사양 생성"""
    return HardwareSpec(
        name="Advanced_UART_Controller",
        device_type="UART",
        vendor_id="0x1234",
        device_id="0x5678",
        base_address="0x40011000",
        irq_number=37,
        registers={
            "CTRL": "0x00",
            "STATUS": "0x04",
            "DATA": "0x08",
            "BAUDRATE": "0x0C",
            "FIFO_CTRL": "0x10",
            "INT_ENABLE": "0x14",
            "INT_STATUS": "0x18"
        },
        protocols=["RS232", "RS485", "RS422"],
        timing_constraints={"max_baud_rate": 921600, "min_baud_rate": 9600},
        power_requirements={"voltage": "3.3V", "current": "50mA"}
    )

def create_sample_requirements() -> DriverRequirement:
    """샘플 드라이버 요구사항 생성"""
    return DriverRequirement(
        target_os="linux",
        architecture="arm64",
        kernel_version="5.15.0",
        realtime_requirements=False,
        safety_critical=False,
        power_management=True,
        hot_plug_support=True
    )

def generate_driver_workflow(args: argparse.Namespace) -> Dict[str, Any]:
    """드라이버 생성 워크플로우"""
    logger.info("=== AI 드라이버 생성 워크플로우 시작 ===")
    
    # API 키 확인
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("OPENAI_API_KEY 환경 변수가 설정되지 않았습니다.")
        return {"success": False, "error": "API key not found"}
    
    # AI 모델 및 생성기 초기화
    ai_model = OpenAICodeGenerator(api_key)
    generator = DriverGenerator(ai_model)
    
    # 하드웨어 사양 및 요구사항 설정
    if args.hardware_spec:
        # 실제 구현에서는 파일에서 로드
        hardware_spec = create_sample_hardware_spec()
    else:
        hardware_spec = create_sample_hardware_spec()
    
    requirements = create_sample_requirements()
    
    logger.info(f"드라이버 생성 시작: {hardware_spec.name}")
    
    # 드라이버 생성
    result = generator.generate_driver(hardware_spec, requirements)
    
    # 반복적 개선 (필요한 경우)
    if not result["success"] and args.improve:
        logger.info("반복적 개선 실행...")
        result = generator.iterative_improvement(result, max_iterations=3)
    
    # 결과 저장
    if result["success"]:
        output_file = f"{hardware_spec.name.lower()}_driver.c"
        with open(output_file, 'w') as f:
            f.write(result["code"])
        
        logger.info(f"드라이버 생성 성공: {output_file}")
        result["output_file"] = output_file
    else:
        logger.error("드라이버 생성 실패")
    
    return result

def verification_workflow(args: argparse.Namespace, driver_result: Dict[str, Any]) -> Dict[str, Any]:
    """검증 워크플로우"""
    logger.info("=== 드라이버 검증 워크플로우 시작 ===")
    
    if not driver_result.get("success"):
        logger.error("드라이버 생성이 실패했으므로 검증을 건너뜁니다.")
        return {"success": False, "error": "No driver to verify"}
    
    # 검증 시스템 초기화
    verification_system = ComprehensiveVerificationSystem(args.config)
    
    # 종합 검증 실행
    driver_code = driver_result["code"]
    source_file = driver_result.get("output_file", "temp_driver.c")
    
    verification_results = verification_system.run_comprehensive_verification(
        driver_code, source_file
    )
    
    # 검증 리포트 생성
    report = verification_system.generate_report(verification_results)
    
    # 리포트 저장
    report_file = "verification_report.txt"
    with open(report_file, 'w') as f:
        f.write(report)
    
    logger.info(f"검증 리포트 저장: {report_file}")
    
    return {
        "success": True,
        "results": verification_results,
        "report_file": report_file
    }

def deployment_workflow(args: argparse.Namespace, verification_result: Dict[str, Any]) -> Dict[str, Any]:
    """배포 워크플로우"""
    logger.info("=== 드라이버 배포 워크플로우 시작 ===")
    
    if not verification_result.get("success"):
        logger.error("검증이 실패했으므로 배포를 건너뜁니다.")
        return {"success": False, "error": "Verification failed"}
    
    # 배포 설정
    config = DeploymentConfig(
        driver_name="AI_Generated_Driver",
        version="1.0.0",
        rollout_strategy="canary",
        canary_percentage=5,
        small_scale_percentage=15,
        medium_scale_percentage=50,
        auto_rollback_enabled=True
    )
    
    # 배포 대상 생성 (데모용)
    targets = [
        DeploymentTarget("dev-01", "Development Server 1", "dev", 100),
        DeploymentTarget("staging-01", "Staging Server 1", "staging", 200),
        DeploymentTarget("prod-01", "Production Server 1", "production", 500),
        DeploymentTarget("prod-02", "Production Server 2", "production", 500),
    ]
    
    # 배포 시스템 구성 요소 초기화
    metrics_collector = MetricsCollector(collection_interval=10)
    health_monitor = HealthMonitor(metrics_collector)
    deployment_manager = GradualDeploymentManager(config, metrics_collector, health_monitor)
    
    # 모니터링 대상 추가
    for target in targets:
        metrics_collector.add_target(target)
    
    # 메트릭 수집 시작
    metrics_collector.start_collection()
    
    try:
        # 점진적 배포 시작
        deployment_success = deployment_manager.start_deployment(targets)
        
        if deployment_success:
            logger.info("배포가 성공적으로 시작되었습니다.")
            
            # 데모용으로 짧은 시간 대기
            import time
            time.sleep(20)
            
            return {"success": True, "message": "Deployment started successfully"}
        else:
            logger.error("배포 시작 실패")
            return {"success": False, "error": "Deployment failed to start"}
    
    finally:
        # 메트릭 수집 중지
        metrics_collector.stop_collection()

def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description="AI 기반 자율 하드웨어 드라이버 개발 시스템"
    )
    
    # 워크플로우 선택
    parser.add_argument(
        "--workflow",
        choices=["generate", "verify", "deploy", "full"],
        default="full",
        help="실행할 워크플로우 선택"
    )
    
    # 드라이버 생성 옵션
    parser.add_argument(
        "--hardware-spec",
        help="하드웨어 사양 파일 경로"
    )
    
    parser.add_argument(
        "--improve",
        action="store_true",
        help="반복적 개선 활성화"
    )
    
    # 검증 옵션
    parser.add_argument(
        "--config",
        default="verification_config.yaml",
        help="검증 설정 파일 경로"
    )
    
    # 일반 옵션
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="상세 로그 출력"
    )
    
    args = parser.parse_args()
    
    # 로깅 레벨 설정
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger.info("AI 기반 자율 하드웨어 드라이버 개발 시스템 시작")
    
    try:
        # 워크플로우 실행
        if args.workflow in ["generate", "full"]:
            driver_result = generate_driver_workflow(args)
            
            if args.workflow == "generate":
                print_results("드라이버 생성", driver_result)
                return
        else:
            driver_result = {"success": True, "code": "// Dummy driver code"}
        
        if args.workflow in ["verify", "full"]:
            verification_result = verification_workflow(args, driver_result)
            
            if args.workflow == "verify":
                print_results("드라이버 검증", verification_result)
                return
        else:
            verification_result = {"success": True}
        
        if args.workflow in ["deploy", "full"]:
            deployment_result = deployment_workflow(args, verification_result)
            print_results("드라이버 배포", deployment_result)
        
        if args.workflow == "full":
            logger.info("전체 워크플로우 완료!")
    
    except KeyboardInterrupt:
        logger.info("사용자에 의해 중단됨")
    except Exception as e:
        logger.error(f"실행 중 오류 발생: {e}")
        sys.exit(1)

def print_results(workflow_name: str, result: Dict[str, Any]):
    """결과 출력"""
    print(f"\n{'='*60}")
    print(f"{workflow_name} 결과")
    print(f"{'='*60}")
    
    if result.get("success"):
        print("✅ 성공")
        
        if "output_file" in result:
            print(f"📁 출력 파일: {result['output_file']}")
        
        if "report_file" in result:
            print(f"📊 리포트 파일: {result['report_file']}")
        
        if "message" in result:
            print(f"💬 메시지: {result['message']}")
    
    else:
        print("❌ 실패")
        if "error" in result:
            print(f"🚨 오류: {result['error']}")
    
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()

