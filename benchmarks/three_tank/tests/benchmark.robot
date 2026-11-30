*** Settings ***
Suite Setup       Renode Suite Setup
Suite Teardown    Renode Suite Teardown
Test Teardown     Renode Test Teardown
Resource          ${RENODEKEYWORDS}
Library           String
Library           OperatingSystem

*** Variables ***
${SCENARIO}       fV1_noise
@{VARIANTS}       int_f64    diff_f64    int_f32    diff_f32    int_q20    diff_q20

*** Test Cases ***
Validate And Measure Six Variants
    Remove File    ${CURDIR}/../results/renode_${SCENARIO}.csv
    Execute Command    mach create "TinyFDI"
    Execute Command    machine LoadPlatformDescription @platforms/boards/stm32f4_discovery-kit.repl
    Execute Command    sysbus LoadELF @${CURDIR}/../build/zephyr/zephyr.elf
    Create Terminal Tester    sysbus.usart2
    Create Log Tester    60
    FOR    ${v}    IN    @{VARIANTS}
        Execute Command    cpu AddHook `sysbus GetSymbolAddress "${v}_start"` "self.WarningLog('${v}_START: %d' % self.ExecutedInstructions)"
        Execute Command    cpu AddHook `sysbus GetSymbolAddress "${v}_end"` "self.WarningLog('${v}_END: %d' % self.ExecutedInstructions)"
    END
    Start Emulation
    ${csv}=    Set Variable    scenario,variant,samples,instructions,instructions_per_sample\n
    FOR    ${v}    IN    @{VARIANTS}
        ${a}=    Wait For Log Entry    ${v}_START:
        ${b}=    Wait For Log Entry    ${v}_END:
        ${a}=    Fetch From Right    ${a}    ${v}_START:
        ${b}=    Fetch From Right    ${b}    ${v}_END:
        ${n}=    Evaluate    int($b)-int($a)
        Should Be True    ${n} > 0
        ${avg}=    Evaluate    $n/1000
        Log To Console    ${v}: ${n} instructions (${avg}/sample)
        ${csv}=    Catenate    SEPARATOR=    ${csv}    ${SCENARIO},${v},1000,${n},${avg}\n
    END
    Wait For Line On Uart    DATASET: ${SCENARIO}
    Wait For Line On Uart    SAMPLES: 1000
    FOR    ${v}    IN    @{VARIANTS}
        Wait For Line On Uart    ${v}_ERRORS: 0
        IF    '${v}' == 'int_q20' or '${v}' == 'diff_q20'
            Wait For Line On Uart    ${v}_FAULTS: 0
            Wait For Line On Uart    ${v}_MEMORY: 12,12
        ELSE IF    '${v}' == 'int_f64' or '${v}' == 'diff_f64'
            Wait For Line On Uart    ${v}_MEMORY: 16,24
        ELSE
            Wait For Line On Uart    ${v}_MEMORY: 8,12
        END
    END
    Wait For Line On Uart    BENCHMARK_FINISHED
    Create File    ${CURDIR}/../results/renode_${SCENARIO}.csv    ${csv}
