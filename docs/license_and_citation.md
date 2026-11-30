# 라이선스와 소프트웨어 인용 정보 — 한글 검토본

패키지는 계정별 메타데이터 없이 실행할 수 있습니다. 저자 목록, 소속, 이메일, 저장소 URL, DOI와 라이선스는 연구자를 대신해 지정하지 않았습니다. 이번 자료는 한글 검토본이며, 검토 의견을 반영한 뒤 영문 공개본을 준비합니다.

## 라이선스 선택

저장소 루트의 `LICENSE`는 MIT 문구이며 저작권자는 `Sun-Ho Kim`으로 적었습니다. 공개 전에 저작권자 표기와 라이선스 선택을 공저자·소속 기관 규정에 맞게 확인하세요. `templates/LICENSE-MIT.txt.template`은 원본 템플릿입니다.

권리자가 MIT를 선택하면 연도와 권리자 자리표시자를 실제 정보로 바꾸고, 완성한 표준 문구를 저장소 루트의 `LICENSE`로 저장합니다. 선택한 라이선스를 빌드 도구가 지원하는 형식으로 `pyproject.toml`에도 반영합니다. 다른 라이선스를 선택하면 해당 라이선스 문구와 메타데이터를 사용하며, 서로 충돌하는 활성 라이선스 선언을 남기지 않습니다.

템플릿 출처는 [Choose a License: MIT](https://choosealicense.com/licenses/mit/)입니다. 외부 의존 라이브러리에는 각 프로젝트의 배포 조건이 적용됩니다.

## 소프트웨어 인용

`CITATION.cff.example`에는 실제 패키지 제목·버전과 저자·저장소 정보를 채울 자리표시자가 있습니다. 해당 항목을 실제 정보로 바꾸고 실제 릴리스 날짜를 넣은 뒤, 메타데이터가 준비되면 `CITATION.cff`로 이름을 바꿉니다.

소프트웨어 인용과 논문 인용은 목적이 다릅니다. 올바른 논문 정보가 확정되어 있고 저자가 그렇게 표시하기를 원하는 경우에만 `preferred-citation`에 논문을 추가합니다. 별도 CEA 과당 예측 논문의 DOI를 이 궤적 코드나 궤적 원고의 DOI처럼 사용하지 않습니다.

활성 인용 파일에 가상의 DOI나 자리표시자 저장소 URL을 넣지 않습니다. DOI는 실제로 발급되기 전에는 필수 항목이 아닙니다.

## 공개 전에 채울 정보

- 저작권자와 선택한 라이선스
- 코드 저자 목록
- 실제 저장소 URL
- 실제 릴리스 날짜
- 발급된 경우 소프트웨어 DOI 및 정확한 관련 논문 정보

형식은 [GitHub CITATION 파일 공식 안내](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)에서 확인할 수 있습니다.
