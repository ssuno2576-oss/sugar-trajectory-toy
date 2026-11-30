# 라이선스와 소프트웨어 인용 정보

패키지는 계정별 메타데이터 없이 실행할 수 있습니다. 저자 목록, 소속, 저장소 URL과 라이선스는 `LICENSE`와 `CITATION.cff`에 기재했습니다. DOI는 지정하지 않았습니다.

## 라이선스 선택

저장소 루트의 `LICENSE`는 MIT 문구이며 저작권자는 `Sun-Ho Kim and Sun Woo Chung`입니다. `templates/LICENSE-MIT.txt.template`은 원본 템플릿입니다.

권리자가 MIT를 선택하면 연도와 권리자 자리표시자를 실제 정보로 바꾸고, 완성한 표준 문구를 저장소 루트의 `LICENSE`로 저장합니다. 선택한 라이선스를 빌드 도구가 지원하는 형식으로 `pyproject.toml`에도 반영합니다. 다른 라이선스를 선택하면 해당 라이선스 문구와 메타데이터를 사용하며, 서로 충돌하는 활성 라이선스 선언을 남기지 않습니다.

템플릿 출처는 [Choose a License: MIT](https://choosealicense.com/licenses/mit/)입니다. 외부 의존 라이브러리에는 각 프로젝트의 배포 조건이 적용됩니다.

## 소프트웨어 인용

`CITATION.cff`에는 패키지 제목·버전·저자·저장소 정보가 들어 있습니다. 실제 릴리스 날짜를 정했거나 DOI가 발급되면 해당 항목을 갱신합니다.

소프트웨어 인용과 논문 인용은 목적이 다릅니다. 올바른 논문 정보가 확정되어 있고 저자가 그렇게 표시하기를 원하는 경우에만 `preferred-citation`에 논문을 추가합니다. 별도 CEA 과당 예측 논문의 DOI를 이 궤적 코드나 궤적 원고의 DOI처럼 사용하지 않습니다.

활성 인용 파일에 가상의 DOI나 자리표시자 저장소 URL을 넣지 않습니다. DOI는 실제로 발급되기 전에는 필수 항목이 아닙니다.

## 갱신할 정보

- 릴리스 날짜와 발급된 소프트웨어 DOI(해당하는 경우)

형식은 [GitHub CITATION 파일 공식 안내](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)에서 확인할 수 있습니다.
