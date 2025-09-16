#!/usr/bin/env python3
"""
AI 기반 자율 하드웨어 드라이버 생성기
문서의 4장 실용적 개발 가이드라인을 바탕으로 구현
"""

import json
import os
import subprocess
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod
import openai
from jinja2 import Template

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class HardwareSpec:
    """하드웨어 사양 정의"""
    name: str
    device_type: str  # GPIO, UART, SPI, I2C, PCI, USB 등
    vendor_id: Optional[str] = None
    device_id: Optional[str] = None
    base_address: Optional[str] = None
    irq_number: Optional[int] = None
    registers: Optional[Dict[str, str]] = None
    protocols: Optional[List[str]] = None
    timing_constraints: Optional[Dict[str, int]] = None
    power_requirements: Optional[Dict[str, str]] = None

@dataclass
class DriverRequirement:
    """드라이버 요구사항 정의"""
    target_os: str  # linux, windows, freebsd
    architecture: str  # x86, arm, arm64, riscv
    kernel_version: str
    realtime_requirements: bool = False
    safety_critical: bool = False
    power_management: bool = False
    hot_plug_support: bool = False

class AIModelInterface(ABC):
    """AI 모델 인터페이스 추상 클래스"""
    
    @abstractmethod
    def generate_code(self, prompt: str, max_tokens: int = 2000) -> str:
        pass
    
    @abstractmethod
    def analyze_hardware_spec(self, spec: HardwareSpec) -> Dict:
        pass

class OpenAICodeGenerator(AIModelInterface):
    """OpenAI GPT를 사용한 코드 생성기"""
    
    def __init__(self, api_key: str, model: str = "gpt-4.1-mini"):
        self.client = openai.OpenAI(api_key=api_key)
        self.model = model
    
    def generate_code(self, prompt: str, max_tokens: int = 2000) -> str:
        """코드 생성"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert systems programmer specializing in hardware driver development."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=0.3  # 일관성을 위해 낮은 temperature 사용
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"코드 생성 실패: {e}")
            return ""
    
    def analyze_hardware_spec(self, spec: HardwareSpec) -> Dict:
        """하드웨어 사양 분석"""
        analysis_prompt = f"""
        Analyze this hardware specification and provide insights:
        Device: {spec.name}
        Type: {spec.device_type}
        Vendor ID: {spec.vendor_id}
        Device ID: {spec.device_id}
        Registers: {spec.registers}
        Protocols: {spec.protocols}
        
        Provide analysis in JSON format with complexity_level, required_features, and potential_issues.
        """
        
        response = self.generate_code(analysis_prompt, 500)
        try:
            return json.loads(response)
        except:
            return {"complexity_level": "medium", "required_features": [], "potential_issues": []}

class HardwareSpecParser:
    """하드웨어 사양서 파싱 클래스"""
    
    def parse_datasheet(self, file_path: str) -> HardwareSpec:
        """데이터시트에서 하드웨어 사양 추출"""
        # 실제 구현에서는 PDF 파싱, 자연어 처리 등을 활용
        logger.info(f"파싱 중: {file_path}")
        
        # 예시 데이터 반환 (실제로는 문서에서 추출)
        return HardwareSpec(
            name="Example UART Controller",
            device_type="UART",
            base_address="0x40011000",
            irq_number=37,
            registers={
                "CTRL": "0x00",
                "STATUS": "0x04",
                "DATA": "0x08",
                "BAUD": "0x0C"
            },
            protocols=["RS232", "RS485"],
            timing_constraints={"baud_rate": 115200}
        )

class CodeValidator:
    """생성된 코드 검증 클래스"""
    
    def __init__(self):
        self.static_analyzers = ["gcc", "clang", "cppcheck"]
    
    def validate_syntax(self, code: str, language: str = "c") -> Tuple[bool, List[str]]:
        """구문 검증"""
        temp_file = f"temp_driver.{language}"
        try:
            with open(temp_file, 'w') as f:
                f.write(code)
            
            # GCC로 컴파일 테스트
            result = subprocess.run(
                ["gcc", "-c", "-Wall", "-Wextra", temp_file],
                capture_output=True,
                text=True
            )
            
            os.remove(temp_file)
            
            if result.returncode == 0:
                return True, []
            else:
                return False, result.stderr.split('\n')
                
        except Exception as e:
            return False, [str(e)]
    
    def static_analysis(self, code: str) -> Dict[str, List[str]]:
        """정적 분석 수행"""
        issues = {
            "warnings": [],
            "errors": [],
            "security_issues": []
        }
        
        # 간단한 패턴 매칭 기반 분석 (실제로는 더 정교한 도구 사용)
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if "malloc" in line and "free" not in code:
                issues["warnings"].append(f"라인 {i}: 메모리 누수 가능성")
            if "strcpy" in line:
                issues["security_issues"].append(f"라인 {i}: 버퍼 오버플로우 위험")
            if "TODO" in line or "FIXME" in line:
                issues["warnings"].append(f"라인 {i}: 미완성 코드")
        
        return issues

class DriverGenerator:
    """메인 드라이버 생성기 클래스"""
    
    def __init__(self, ai_model: AIModelInterface):
        self.ai_model = ai_model
        self.spec_parser = HardwareSpecParser()
        self.validator = CodeValidator()
        self.templates = self._load_templates()
    
    def _load_templates(self) -> Dict[str, Template]:
        """코드 템플릿 로드"""
        templates = {}
        
        # Linux 커널 모듈 템플릿
        linux_template = """
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/init.h>
#include <linux/io.h>
#include <linux/interrupt.h>
#include <linux/platform_device.h>

#define DEVICE_NAME "{{ device_name }}"
#define DRIVER_VERSION "1.0.0"

/* 하드웨어 레지스터 정의 */
{% for reg_name, reg_addr in registers.items() %}
#define {{ reg_name }}_REG {{ reg_addr }}
{% endfor %}

/* 디바이스 구조체 */
struct {{ device_name.lower() }}_dev {
    void __iomem *base;
    int irq;
    struct device *dev;
};

/* {{ ai_generated_functions }} */

static int {{ device_name.lower() }}_probe(struct platform_device *pdev)
{
    /* 프로브 함수 구현 */
    dev_info(&pdev->dev, "{{ device_name }} driver probed\\n");
    return 0;
}

static int {{ device_name.lower() }}_remove(struct platform_device *pdev)
{
    /* 제거 함수 구현 */
    dev_info(&pdev->dev, "{{ device_name }} driver removed\\n");
    return 0;
}

static struct platform_driver {{ device_name.lower() }}_driver = {
    .probe = {{ device_name.lower() }}_probe,
    .remove = {{ device_name.lower() }}_remove,
    .driver = {
        .name = DEVICE_NAME,
    },
};

module_platform_driver({{ device_name.lower() }}_driver);

MODULE_LICENSE("GPL");
MODULE_AUTHOR("AI Driver Generator");
MODULE_DESCRIPTION("{{ device_name }} Driver");
MODULE_VERSION(DRIVER_VERSION);
"""
        
        templates['linux'] = Template(linux_template)
        return templates
    
    def generate_prompt(self, spec: HardwareSpec, req: DriverRequirement) -> str:
        """AI 모델용 프롬프트 생성"""
        prompt = f"""
Generate a {req.target_os} kernel driver for {spec.name} ({spec.device_type}).

Hardware Specifications:
- Device Type: {spec.device_type}
- Base Address: {spec.base_address}
- IRQ: {spec.irq_number}
- Registers: {json.dumps(spec.registers, indent=2) if spec.registers else 'None'}
- Protocols: {spec.protocols}

Requirements:
- Target OS: {req.target_os}
- Architecture: {req.architecture}
- Kernel Version: {req.kernel_version}
- Real-time: {req.realtime_requirements}
- Safety Critical: {req.safety_critical}
- Power Management: {req.power_management}

Please generate:
1. Complete driver initialization and cleanup functions
2. Interrupt handler if needed
3. Device file operations (read/write/ioctl)
4. Error handling and recovery mechanisms
5. Proper resource management
6. Inline comments explaining the logic

Follow Linux kernel coding standards and best practices.
Include proper error checking and resource cleanup.
Make the code production-ready and maintainable.
"""
        return prompt
    
    def generate_driver(self, spec: HardwareSpec, req: DriverRequirement) -> Dict:
        """드라이버 생성 메인 함수"""
        logger.info(f"{spec.name} 드라이버 생성 시작")
        
        # 1단계: 하드웨어 사양 분석
        analysis = self.ai_model.analyze_hardware_spec(spec)
        logger.info(f"하드웨어 분석 완료: {analysis}")
        
        # 2단계: AI 코드 생성
        prompt = self.generate_prompt(spec, req)
        generated_code = self.ai_model.generate_code(prompt)
        
        if not generated_code:
            return {"success": False, "error": "코드 생성 실패"}
        
        # 3단계: 템플릿과 결합
        template = self.templates.get(req.target_os)
        if template:
            template_vars = {
                "device_name": spec.name.replace(" ", "_"),
                "registers": spec.registers or {},
                "ai_generated_functions": generated_code
            }
            final_code = template.render(**template_vars)
        else:
            final_code = generated_code
        
        # 4단계: 코드 검증
        syntax_ok, syntax_errors = self.validator.validate_syntax(final_code)
        static_issues = self.validator.static_analysis(final_code)
        
        # 5단계: 결과 반환
        result = {
            "success": syntax_ok,
            "code": final_code,
            "analysis": analysis,
            "validation": {
                "syntax_errors": syntax_errors,
                "static_issues": static_issues
            },
            "metadata": {
                "device_name": spec.name,
                "device_type": spec.device_type,
                "target_os": req.target_os,
                "generated_lines": len(final_code.split('\n'))
            }
        }
        
        if syntax_ok:
            logger.info("드라이버 생성 성공")
        else:
            logger.warning(f"드라이버 생성 완료 (구문 오류 있음): {len(syntax_errors)}개 오류")
        
        return result
    
    def iterative_improvement(self, initial_result: Dict, max_iterations: int = 3) -> Dict:
        """반복적 개선 (문서의 4.1.2에서 언급)"""
        current_result = initial_result
        
        for iteration in range(max_iterations):
            if current_result["success"]:
                break
            
            logger.info(f"반복 개선 {iteration + 1}/{max_iterations}")
            
            # 오류 분석 및 개선 프롬프트 생성
            error_prompt = f"""
The following code has compilation errors:
{current_result["code"]}

Errors:
{chr(10).join(current_result["validation"]["syntax_errors"])}

Please fix these errors and provide the corrected code:
"""
            
            improved_code = self.ai_model.generate_code(error_prompt)
            if improved_code:
                syntax_ok, syntax_errors = self.validator.validate_syntax(improved_code)
                static_issues = self.validator.static_analysis(improved_code)
                
                current_result.update({
                    "success": syntax_ok,
                    "code": improved_code,
                    "validation": {
                        "syntax_errors": syntax_errors,
                        "static_issues": static_issues
                    }
                })
        
        return current_result

def main():
    """메인 실행 함수 - 사용 예제"""
    
    # API 키 설정 (실제 환경에서는 환경 변수 사용)
    api_key = os.getenv("OPENAI_API_KEY", "your-api-key-here")
    
    # AI 모델 초기화
    ai_model = OpenAICodeGenerator(api_key)
    
    # 드라이버 생성기 초기화
    generator = DriverGenerator(ai_model)
    
    # 예시 하드웨어 사양
    uart_spec = HardwareSpec(
        name="Advanced UART Controller",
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
            "FIFO_CTRL": "0x10"
        },
        protocols=["RS232", "RS485", "RS422"],
        timing_constraints={"max_baud_rate": 921600}
    )
    
    # 드라이버 요구사항
    requirements = DriverRequirement(
        target_os="linux",
        architecture="arm64",
        kernel_version="5.15.0",
        realtime_requirements=False,
        safety_critical=False,
        power_management=True,
        hot_plug_support=True
    )
    
    # 드라이버 생성
    result = generator.generate_driver(uart_spec, requirements)
    
    # 반복적 개선 적용
    if not result["success"]:
        result = generator.iterative_improvement(result)
    
    # 결과 출력
    print("=" * 80)
    print("AI 기반 드라이버 생성 결과")
    print("=" * 80)
    print(f"성공 여부: {result['success']}")
    print(f"디바이스: {result['metadata']['device_name']}")
    print(f"타입: {result['metadata']['device_type']}")
    print(f"대상 OS: {result['metadata']['target_os']}")
    print(f"생성된 코드 라인 수: {result['metadata']['generated_lines']}")
    
    if result["validation"]["syntax_errors"]:
        print(f"\n구문 오류 ({len(result['validation']['syntax_errors'])}개):")
        for error in result["validation"]["syntax_errors"][:5]:  # 처음 5개만 표시
            print(f"  - {error}")
    
    if result["validation"]["static_issues"]["warnings"]:
        print(f"\n정적 분석 경고 ({len(result['validation']['static_issues']['warnings'])}개):")
        for warning in result["validation"]["static_issues"]["warnings"][:3]:
            print(f"  - {warning}")
    
    # 생성된 코드를 파일로 저장
    output_file = f"{uart_spec.name.replace(' ', '_').lower()}_driver.c"
    with open(output_file, 'w') as f:
        f.write(result["code"])
    
    print(f"\n생성된 드라이버 코드가 '{output_file}'에 저장되었습니다.")

if __name__ == "__main__":
    main()

