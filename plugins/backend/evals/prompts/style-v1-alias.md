在 `internal/biz/k8s.go` 同时导入 `github.com/kubernetes/api/core/v1` 和 `github.com/kubernetes/apimachinery/pkg/apis/meta/v1beta1`，并各引用一个类型，避免包名冲突。
