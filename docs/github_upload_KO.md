# GitHub에 올리는 방법

이 폴더가 저장소 루트가 되도록 올립니다. `README.md`, `pyproject.toml`, `src`, `tests`, `examples`, `docs`, `.github`가 저장소의 첫 화면에서 보이는 구조입니다. ZIP 파일 하나만 올리면 소스와 README를 바로 탐색하기 어렵습니다.

## 1. 로컬 실행 확인

압축을 푼 `sugar-trajectory-toy` 폴더에서 실행합니다.

```bash
python -m pip install -e .
python -m sugar_trajectory demo --out outputs/demo --seed 42
python -m unittest discover -s tests -v
```

`outputs/demo`의 그림과 CSV를 열어 결과를 확인합니다. 자동 생성한 출력 폴더는 기본적으로 Git 관리에서 제외하도록 준비했습니다.

## 2. 저장소 생성

GitHub에서 새 저장소를 만들고 원하는 이름을 지정합니다. 예를 들어 `sugar-trajectory-toy`를 사용할 수 있습니다. 아래 명령의 `<OWNER>`와 `<REPOSITORY>`는 실제 계정·조직명과 저장소명으로 바꿉니다.

이 폴더의 내용을 그대로 올릴 경우 GitHub 쪽에서 README와 `.gitignore`를 미리 생성하지 않은 빈 저장소로 시작하면 됩니다. 라이선스와 인용 파일의 선택·작성은 [별도 안내](license_and_citation.md)를 따릅니다.

## 3A. Git 명령으로 올리기

다음은 새 빈 원격 저장소에 첫 업로드를 하는 예입니다.

```bash
git init
git branch -M main
git add .
git commit -m "Add synthetic sugar trajectory package"
git remote add origin https://github.com/<OWNER>/<REPOSITORY>.git
git push -u origin main
```

Git이 작성자 설정을 요청하면 본인의 이름과 공개에 사용할 이메일을 설정합니다. 계정 인증은 GitHub의 안내에 따라 진행합니다. 패키지에는 인증 정보나 특정 계정 URL을 넣지 않았습니다.

## 3B. 웹에서 올리기

빈 저장소에서 파일 업로드 화면을 열어 압축을 푼 내용을 추가할 수도 있습니다. 기존 저장소에서는 **Add file → Upload files**를 사용합니다. 파일 구조를 확인한 후 변경 내용을 커밋합니다.

`.github/workflows`와 `.gitignore`가 빠지지 않았는지 확인합니다. 파일 선택 창에서 점으로 시작하는 항목이 보이지 않으면 숨김 항목 표시를 켜거나 Git 명령을 사용합니다. 전체 폴더를 올린 뒤 루트가 `sugar-trajectory-toy/sugar-trajectory-toy/...`처럼 한 단계 더 깊어지지 않았는지도 확인합니다.

## 4. GitHub에서 확인

저장소 첫 화면에 README가 표시되는지, `src/sugar_trajectory`와 `tests`가 존재하는지 확인합니다. **Actions** 탭에서는 포함한 자동 검사 작업의 상태를 볼 수 있습니다. 로컬 검사를 통과했다는 기록과 GitHub 작업의 실제 성공 여부는 구분합니다.

코드를 업데이트한 뒤에는 다음 순서로 반영할 수 있습니다.

```bash
git add .
git commit -m "Describe the change"
git push
```

## 5. 논문에서 인용할 버전 남기기

저자와 라이선스 메타데이터를 정리하고 원격 검사를 확인한 뒤 버전 태그와 GitHub Release를 만들 수 있습니다. 이 패키지의 시작 버전은 `0.1.0`입니다.

```bash
git tag v0.1.0
git push origin v0.1.0
```

태그는 특정 코드 상태를 가리킵니다. 후속 변경을 같은 태그에 덮어쓰기보다 새 버전으로 남기면 원고에서 사용한 코드를 구분하기 쉽습니다. DOI가 필요하면 저장소와 연계한 별도 보존 서비스를 사용할 수 있지만, 이 패키지에는 아직 발급되지 않은 DOI를 적지 않았습니다.

## 공식 안내

- [GitHub에 파일 추가하기](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
- [Python GitHub Actions](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)
- [CITATION.cff 안내](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-citation-files)
